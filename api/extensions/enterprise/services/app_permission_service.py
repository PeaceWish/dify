"""
App permission service for managing enterprise app permissions.
"""
import logging
from typing import Any

from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseApp, EnterpriseAppPermission

logger = logging.getLogger(__name__)


class AppPermissionService:
    """Service for app permission management."""

    @classmethod
    def get_app_extensions(cls, tenant_id: str) -> list[EnterpriseApp]:
        """
        Get all enterprise app extensions for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of EnterpriseApp
        """
        # Query through Dify apps to get tenant's apps
        from models.model import App

        apps = (
            db.session.query(EnterpriseApp)
            .join(App, EnterpriseApp.app_id == App.id)
            .filter(App.tenant_id == tenant_id)
            .all()
        )
        return apps

    @classmethod
    def get_app_extension(cls, app_id: str) -> EnterpriseApp | None:
        """
        Get enterprise app extension by Dify app ID.

        Args:
            app_id: Dify app ID

        Returns:
            EnterpriseApp or None
        """
        return EnterpriseApp.get_by_app_id(app_id)

    @classmethod
    def create_app_extension(
        cls,
        app_id: str,
        scope: str = "department",
        classification_level: int = 30
    ) -> EnterpriseApp:
        """
        Create an enterprise app extension.

        Args:
            app_id: Dify app ID
            scope: Access scope (department/company/public/specified)
            classification_level: Security classification level

        Returns:
            Created EnterpriseApp

        Raises:
            ValueError: If app already exists or validation fails
        """
        # Check if extension already exists
        existing = EnterpriseApp.get_by_app_id(app_id)
        if existing:
            raise ValueError(f"Enterprise app extension for {app_id} already exists")

        # Validate scope
        valid_scopes = ["department", "company", "public", "specified"]
        if scope not in valid_scopes:
            raise ValueError(
                f"Invalid scope {scope}. Must be one of {valid_scopes}"
            )

        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        # Create extension
        extension = EnterpriseApp(
            app_id=app_id,
            scope=scope,
            classification_level=classification_level
        )
        db.session.add(extension)
        db.session.commit()
        db.session.refresh(extension)

        logger.info(f"Created enterprise app extension for {app_id}")
        return extension

    @classmethod
    def update_app_extension(
        cls,
        app_id: str,
        scope: str | None = None,
        classification_level: int | None = None
    ) -> EnterpriseApp:
        """
        Update an enterprise app extension.

        Args:
            app_id: Dify app ID
            scope: New access scope (optional)
            classification_level: New classification level (optional)

        Returns:
            Updated EnterpriseApp

        Raises:
            ValueError: If app not found or validation fails
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        if scope is not None:
            valid_scopes = ["department", "company", "public", "specified"]
            if scope not in valid_scopes:
                raise ValueError(
                    f"Invalid scope {scope}. Must be one of {valid_scopes}"
                )
            extension.scope = scope

        if classification_level is not None:
            valid_levels = [10, 20, 30, 40]
            if classification_level not in valid_levels:
                raise ValueError(
                    f"Invalid classification level {classification_level}. "
                    f"Must be one of {valid_levels}"
                )
            extension.classification_level = classification_level

        db.session.commit()
        db.session.refresh(extension)

        logger.info(f"Updated enterprise app extension for {app_id}")
        return extension

    @classmethod
    def delete_app_extension(cls, app_id: str) -> None:
        """
        Delete an enterprise app extension.

        Args:
            app_id: Dify app ID

        Raises:
            ValueError: If app not found
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        db.session.delete(extension)
        db.session.commit()

        logger.info(f"Deleted enterprise app extension for {app_id}")

    @classmethod
    def grant_permission_to_account(
        cls,
        app_id: str,
        account_id: str,
        granted_by: str
    ) -> EnterpriseAppPermission:
        """
        Grant app permission to an account.

        Args:
            app_id: Dify app ID
            account_id: Account ID to grant permission to
            granted_by: Account ID of user granting permission

        Returns:
            Created EnterpriseAppPermission

        Raises:
            ValueError: If app not found or permission already exists
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        # Check if permission already exists
        existing = (
            db.session.query(EnterpriseAppPermission)
            .filter(
                EnterpriseAppPermission.enterprise_app_id == extension.id,
                EnterpriseAppPermission.account_id == account_id
            )
            .first()
        )
        if existing:
            raise ValueError(
                f"Permission for app {app_id} and account {account_id} already exists"
            )

        permission = EnterpriseAppPermission(
            enterprise_app_id=extension.id,
            account_id=account_id,
            department_id=None,
            granted_by=granted_by
        )
        db.session.add(permission)
        db.session.commit()
        db.session.refresh(permission)

        logger.info(f"Granted app {app_id} permission to account {account_id}")
        return permission

    @classmethod
    def grant_permission_to_department(
        cls,
        app_id: str,
        department_id: str,
        granted_by: str
    ) -> EnterpriseAppPermission:
        """
        Grant app permission to a department.

        Args:
            app_id: Dify app ID
            department_id: Department ID to grant permission to
            granted_by: Account ID of user granting permission

        Returns:
            Created EnterpriseAppPermission

        Raises:
            ValueError: If app not found or permission already exists
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        # Check if permission already exists
        existing = (
            db.session.query(EnterpriseAppPermission)
            .filter(
                EnterpriseAppPermission.enterprise_app_id == extension.id,
                EnterpriseAppPermission.department_id == department_id
            )
            .first()
        )
        if existing:
            raise ValueError(
                f"Permission for app {app_id} and department {department_id} already exists"
            )

        permission = EnterpriseAppPermission(
            enterprise_app_id=extension.id,
            account_id=None,
            department_id=department_id,
            granted_by=granted_by
        )
        db.session.add(permission)
        db.session.commit()
        db.session.refresh(permission)

        logger.info(f"Granted app {app_id} permission to department {department_id}")
        return permission

    @classmethod
    def revoke_permission_from_account(cls, app_id: str, account_id: str) -> None:
        """
        Revoke app permission from an account.

        Args:
            app_id: Dify app ID
            account_id: Account ID to revoke permission from

        Raises:
            ValueError: If permission not found
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        permission = (
            db.session.query(EnterpriseAppPermission)
            .filter(
                EnterpriseAppPermission.enterprise_app_id == extension.id,
                EnterpriseAppPermission.account_id == account_id
            )
            .first()
        )

        if not permission:
            raise ValueError(
                f"Permission for app {app_id} and account {account_id} not found"
            )

        db.session.delete(permission)
        db.session.commit()

        logger.info(f"Revoked app {app_id} permission from account {account_id}")

    @classmethod
    def revoke_permission_from_department(cls, app_id: str, department_id: str) -> None:
        """
        Revoke app permission from a department.

        Args:
            app_id: Dify app ID
            department_id: Department ID to revoke permission from

        Raises:
            ValueError: If permission not found
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        permission = (
            db.session.query(EnterpriseAppPermission)
            .filter(
                EnterpriseAppPermission.enterprise_app_id == extension.id,
                EnterpriseAppPermission.department_id == department_id
            )
            .first()
        )

        if not permission:
            raise ValueError(
                f"Permission for app {app_id} and department {department_id} not found"
            )

        db.session.delete(permission)
        db.session.commit()

        logger.info(f"Revoked app {app_id} permission from department {department_id}")

    @classmethod
    def get_app_permissions(cls, app_id: str) -> list[EnterpriseAppPermission]:
        """
        Get all permissions for an app.

        Args:
            app_id: Dify app ID

        Returns:
            List of EnterpriseAppPermission

        Raises:
            ValueError: If app not found
        """
        extension = EnterpriseApp.get_by_app_id(app_id)
        if not extension:
            raise ValueError(f"Enterprise app extension for {app_id} not found")

        return (
            db.session.query(EnterpriseAppPermission)
            .filter(EnterpriseAppPermission.enterprise_app_id == extension.id)
            .all()
        )

    @classmethod
    def get_account_permissions(cls, account_id: str) -> list[dict[str, Any]]:
        """
        Get all app permissions for an account.

        Args:
            account_id: Account ID

        Returns:
            List of app permissions with details
        """
        # Get direct permissions
        direct_permissions = (
            db.session.query(EnterpriseAppPermission, EnterpriseApp)
            .join(EnterpriseApp, EnterpriseAppPermission.enterprise_app_id == EnterpriseApp.id)
            .filter(EnterpriseAppPermission.account_id == account_id)
            .all()
        )

        # Get department permissions
        from extensions.enterprise.models import EnterpriseDepartment, EnterpriseAccount
        account = EnterpriseAccount.get_by_account_id(account_id)
        department_permissions = []
        if account and account.department_id:
            # Get all parent departments
            department = db.session.get(EnterpriseDepartment, account.department_id)
            if department:
                # Parse path to get all parent department IDs
                path_parts = department.path.strip("/").split("/") if department.path != "/" else []
                parent_dept_ids = [p for p in path_parts if p]

                # Get permissions for all parent departments
                dept_perms = (
                    db.session.query(EnterpriseAppPermission, EnterpriseApp)
                    .join(EnterpriseApp, EnterpriseAppPermission.enterprise_app_id == EnterpriseApp.id)
                    .filter(
                        EnterpriseAppPermission.department_id.in_(parent_dept_ids + [account.department_id])
                    )
                    .all()
                )
                department_permissions = dept_perms

        # Combine results
        result = []
        for permission, app in direct_permissions:
            result.append({
                "app_id": app.app_id,
                "scope": app.scope,
                "classification_level": app.classification_level,
                "permission_type": "direct",
                "granted_at": permission.created_at.isoformat() if permission.created_at else None
            })

        for permission, app in department_permissions:
            result.append({
                "app_id": app.app_id,
                "scope": app.scope,
                "classification_level": app.classification_level,
                "permission_type": "department",
                "granted_at": permission.created_at.isoformat() if permission.created_at else None
            })

        return result
