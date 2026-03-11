"""
Tests for PermissionService.
"""
import pytest
from extensions.enterprise.services.permission_service import PermissionService
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission
)
from models.account import Account, TenantAccountRole


class TestPermissionService:
    """Test PermissionService."""

    def test_admin_can_access_any_app(self, db_session):
        """Admin can access any app regardless of restrictions."""
        # Arrange
        admin_account = Account(
            email="admin@test.com",
            name="Admin"
        )
        db_session.add(admin_account)
        db_session.flush()

        # Set role as admin
        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=admin_account.id,
            role="admin"
        )
        db_session.add(join)
        db_session.flush()

        # Create app with highest classification (10)
        app = EnterpriseApp(
            app_id="app-1",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            admin_account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_with_matching_classification_can_access(self, db_session):
        """User with sufficient classification level can access app."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=20,  # 秘密
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="company",
            classification_level=30  # 内部（更低）
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_insufficient_classification_denied(self, db_session):
        """User with insufficient classification level is denied."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,  # 非密
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="company",
            classification_level=10  # 机密（更高）
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is False

    def test_disabled_user_denied(self, db_session):
        """Disabled user cannot access any app."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=10,
            status="disabled"  # Disabled
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="public",
            classification_level=40
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is False

    def test_public_scope_accessible_to_all(self, db_session):
        """Public apps are accessible to all enabled users."""
        # Arrange
        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session.add(account)
        db_session.flush()

        from models.account import Tenant, TenantAccountJoin
        tenant = Tenant(id="tenant-1", name="Test Tenant")
        db_session.add(tenant)
        db_session.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session.add(join)
        db_session.flush()

        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,
            status="enabled"
        )
        db_session.add(enterprise_account)
        db_session.flush()

        app = EnterpriseApp(
            app_id="app-1",
            scope="public",
            classification_level=10  # Even highest classification
        )
        db_session.add(app)
        db_session.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            "app-1",
            use_cache=False
        )

        # Assert
        assert result is True
