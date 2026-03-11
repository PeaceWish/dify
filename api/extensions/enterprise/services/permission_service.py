"""
Permission service for enterprise access control.

Implements access control logic based on:
- User role (admin/owner bypass restrictions)
- User classification level
- App/Dataset classification level
- App scope (department/company/public/specified)
- Explicit permission grants
- User account status
"""
import logging
import sqlalchemy as sa
from typing import Literal

from extensions.ext_database import db
from extensions.ext_redis import redis_client
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission,
    EnterpriseDataset, EnterpriseDocument
)
from models.account import Account, TenantAccountRole
from models.model import App

logger = logging.getLogger(__name__)

# Cache configuration
PERMISSION_CACHE_KEY = "enterprise:perm:{account_id}:{resource_type}:{resource_id}"
PERMISSION_CACHE_TTL = 300  # 5 minutes

ScopeType = Literal["department", "company", "public", "specified"]


class PermissionService:
    """Enterprise permission service."""

    @classmethod
    def can_access_app(
        cls,
        account_id: str,
        app_id: str,
        use_cache: bool = True
    ) -> bool:
        """
        Check if user can access an app.

        Args:
            account_id: User account ID
            app_id: App ID
            use_cache: Whether to use permission cache

        Returns:
            True if user can access the app
        """
        # 1. Check cache
        if use_cache:
            cached = cls._get_cached_permission(account_id, "app", app_id)
            if cached is not None:
                return cached

        # 2. Get account and tenant info
        account = db.session.get(Account, account_id)
        if not account or not account.current_tenant:
            return False

        # 3. owner/admin bypass all restrictions
        if TenantAccountRole.is_privileged_role(account.current_role):
            result = True
        else:
            # 4. Get enterprise account
            enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
            if not enterprise_account:
                result = True  # No enterprise restrictions
            else:
                result = cls._check_app_permission(
                    enterprise_account,
                    account,
                    app_id
                )

        # 5. Cache result
        if use_cache:
            cls._set_cached_permission(account_id, "app", app_id, result)

        return result

    @classmethod
    def _check_app_permission(
        cls,
        enterprise_account: EnterpriseAccount,
        account: Account,
        app_id: str
    ) -> bool:
        """Check app permission for non-admin user."""

        # Check account status
        if enterprise_account.status != "enabled":
            return False

        # Get app extension
        enterprise_app = EnterpriseApp.get_by_app_id(app_id)
        if not enterprise_app:
            return True  # No enterprise restrictions

        # Check explicit permission
        if cls._is_explicitly_granted(enterprise_account.id, enterprise_app.id):
            return True

        # Check classification level
        # User can only access resources with level >= their level
        if enterprise_account.classification_level > enterprise_app.classification_level:
            return False

        # Check scope
        if enterprise_app.scope == "public":
            return True
        elif enterprise_app.scope == "company":
            return True
        elif enterprise_app.scope == "department":
            # Check if user is in creator's department
            creator_dept_id = cls._get_app_creator_department(app_id)
            if not creator_dept_id:
                return True
            return cls._is_in_department_or_subtree(
                enterprise_account.department_id,
                creator_dept_id
            )
        elif enterprise_app.scope == "specified":
            # Only explicit permissions allowed
            return False

        return False

    @classmethod
    def _is_explicitly_granted(
        cls,
        enterprise_account_id: str,
        enterprise_app_id: str
    ) -> bool:
        """Check if user has explicit permission grant."""
        enterprise_account = db.session.get(EnterpriseAccount, enterprise_account_id)
        if not enterprise_account:
            return False

        # Check direct account grant
        account_grant = db.session.query(EnterpriseAppPermission).filter(
            EnterpriseAppPermission.enterprise_app_id == enterprise_app_id,
            EnterpriseAppPermission.account_id == enterprise_account.account_id
        ).first()

        if account_grant:
            return True

        # Check department grant
        if enterprise_account.department_id:
            dept_grant = db.session.query(EnterpriseAppPermission).filter(
                EnterpriseAppPermission.enterprise_app_id == enterprise_app_id,
                EnterpriseAppPermission.department_id == enterprise_account.department_id
            ).first()

            if dept_grant:
                return True

        return False

    @classmethod
    def _get_app_creator_department(cls, app_id: str) -> str | None:
        """Get department of app creator."""
        app = db.session.get(App, app_id)
        if not app:
            return None

        enterprise_account = EnterpriseAccount.get_by_account_id(app.created_by)
        return enterprise_account.department_id if enterprise_account else None

    @classmethod
    def _is_in_department_or_subtree(
        cls,
        user_dept_id: str | None,
        target_dept_id: str | None
    ) -> bool:
        """Check if user department is in target department or subtree."""
        if not user_dept_id or not target_dept_id:
            return False

        if user_dept_id == target_dept_id:
            return True

        # Use materialized path for efficient subtree check
        user_dept = db.session.get(EnterpriseDepartment, user_dept_id)
        target_dept = db.session.get(EnterpriseDepartment, target_dept_id)

        if not user_dept or not target_dept:
            return False

        # Check if user's path starts with target's path
        return user_dept.path.startswith(target_dept.path)

    @classmethod
    def can_access_dataset(
        cls,
        account_id: str,
        dataset_id: str,
        use_cache: bool = True
    ) -> bool:
        """
        Check if user can access a dataset.

        Args:
            account_id: User account ID
            dataset_id: Dataset ID
            use_cache: Whether to use permission cache

        Returns:
            True if user can access the dataset
        """
        # Similar logic to can_access_app
        # Get account
        account = db.session.get(Account, account_id)
        if not account or not account.current_tenant:
            return False

        # owner/admin bypass
        if TenantAccountRole.is_privileged_role(account.current_role):
            return True

        # Get enterprise account
        enterprise_account = EnterpriseAccount.get_by_account_id(account_id)
        if not enterprise_account:
            return True  # No enterprise restrictions

        # Check status
        if enterprise_account.status != "enabled":
            return False

        # Get dataset extension
        enterprise_dataset = EnterpriseDataset.get_by_dataset_id(dataset_id)
        if not enterprise_dataset:
            return True  # No enterprise restrictions

        # Check classification level
        return enterprise_account.classification_level <= enterprise_dataset.calculated_level

    @classmethod
    def filter_accessible_apps(
        cls,
        account_id: str,
        app_ids: list[str]
    ) -> list[str]:
        """
        Filter list of app IDs to only accessible ones.

        Args:
            account_id: User account ID
            app_ids: List of app IDs to filter

        Returns:
            List of accessible app IDs
        """
        return [
            app_id for app_id in app_ids
            if cls.can_access_app(account_id, app_id)
        ]

    @classmethod
    def invalidate_cache(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> None:
        """
        Invalidate permission cache for a specific resource.

        Args:
            account_id: User account ID
            resource_type: Resource type (app/dataset)
            resource_id: Resource ID
        """
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            redis_client.delete(cache_key)
        except Exception as e:
            logger.warning(f"Failed to delete cache key {cache_key}: {e}")

    @classmethod
    def invalidate_user_cache(cls, account_id: str) -> None:
        """
        Invalidate all permission cache for a user.

        Args:
            account_id: User account ID
        """
        pattern = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type="*",
            resource_id="*"
        ).replace("*", "")

        try:
            keys = redis_client.keys(f"{pattern}*")
            if keys:
                redis_client.delete(*keys)
        except Exception as e:
            logger.warning(f"Failed to invalidate cache for user {account_id}: {e}")

    @classmethod
    def _get_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str
    ) -> bool | None:
        """Get permission from cache."""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            cached = redis_client.get(cache_key)
            if cached is not None:
                return bool(int(cached))
        except Exception as e:
            logger.warning(f"Failed to get cache key {cache_key}: {e}")
        return None

    @classmethod
    def _set_cached_permission(
        cls,
        account_id: str,
        resource_type: str,
        resource_id: str,
        value: bool
    ) -> None:
        """Set permission in cache."""
        cache_key = PERMISSION_CACHE_KEY.format(
            account_id=account_id,
            resource_type=resource_type,
            resource_id=resource_id
        )
        try:
            redis_client.setex(cache_key, PERMISSION_CACHE_TTL, int(value))
        except Exception as e:
            logger.warning(f"Failed to set cache key {cache_key}: {e}")
