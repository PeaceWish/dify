"""
Integration tests for PermissionService using TestContainers.

These tests use real PostgreSQL and Redis containers to verify
the PermissionService works correctly with actual database operations.

NOTE: These tests require Docker to run and are intended for CI/CD environments.
For local development, ensure Docker is running.
"""
import pytest
from uuid import uuid4

from extensions.enterprise.services.permission_service import PermissionService
from extensions.enterprise.models import (
    EnterpriseAccount, EnterpriseDepartment,
    EnterpriseApp, EnterpriseAppPermission
)
from models.account import Account, Tenant, TenantAccountJoin


class TestPermissionServiceIntegration:
    """Integration tests for PermissionService."""

    def test_admin_can_access_any_app(self, db_session_with_containers):
        """Admin can access any app regardless of restrictions."""
        # Arrange - Create tenant and admin account
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        admin_account = Account(
            email="admin@test.com",
            name="Admin"
        )
        db_session_with_containers.add(admin_account)
        db_session_with_containers.flush()

        # Set role as admin
        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=admin_account.id,
            role="admin"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create app with highest classification (10) and specified scope
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="specified",
            classification_level=10
        )
        db_session_with_containers.add(app)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            admin_account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_with_sufficient_classification_can_access(self, db_session_with_containers):
        """User with sufficient classification level can access app."""
        # Arrange - Create tenant and user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create enterprise account with classification level 20 (Secret)
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=20,
            status="enabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create app with lower classification level 30 (Internal)
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="company",
            classification_level=30
        )
        db_session_with_containers.add(app)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is True

    def test_normal_user_insufficient_classification_denied(self, db_session_with_containers):
        """User with insufficient classification level is denied."""
        # Arrange - Create tenant and user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create enterprise account with classification level 40 (Unclassified - lowest)
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,
            status="enabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create app with higher classification level 10 (Confidential - highest)
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="company",
            classification_level=10
        )
        db_session_with_containers.add(app)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is False

    def test_disabled_user_denied(self, db_session_with_containers):
        """Disabled user cannot access any app."""
        # Arrange - Create tenant and disabled user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create disabled enterprise account
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=10,  # Highest level
            status="disabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create public app with lowest classification
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="public",
            classification_level=40
        )
        db_session_with_containers.add(app)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is False

    def test_public_scope_accessible_to_all(self, db_session_with_containers):
        """Public apps are accessible to all enabled users."""
        # Arrange - Create tenant and user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create enterprise account with lowest classification
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,
            status="enabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create public app with highest classification
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="public",
            classification_level=10
        )
        db_session_with_containers.add(app)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is True

    def test_explicit_permission_grant_allows_access(self, db_session_with_containers):
        """Explicit permission grant allows access to specified scope app."""
        # Arrange - Create tenant and user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create enterprise account
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=40,
            status="enabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create app with specified scope and high classification
        app = EnterpriseApp(
            app_id=str(uuid4()),
            scope="specified",
            classification_level=10
        )
        db_session_with_containers.add(app)
        db_session_with_containers.flush()

        # Grant explicit permission to this user
        permission = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            account_id=account.id,
            granted_by=account.id
        )
        db_session_with_containers.add(permission)
        db_session_with_containers.commit()

        # Act
        result = PermissionService.can_access_app(
            account.id,
            app.app_id,
            use_cache=False
        )

        # Assert
        assert result is True

    def test_filter_accessible_apps(self, db_session_with_containers):
        """Test filtering list of apps to only accessible ones."""
        # Arrange - Create tenant and user
        tenant = Tenant(name="Test Tenant")
        db_session_with_containers.add(tenant)
        db_session_with_containers.flush()

        account = Account(
            email="user@test.com",
            name="User"
        )
        db_session_with_containers.add(account)
        db_session_with_containers.flush()

        join = TenantAccountJoin(
            tenant_id=tenant.id,
            account_id=account.id,
            role="normal"
        )
        db_session_with_containers.add(join)
        db_session_with_containers.flush()

        # Create enterprise account with classification level 30
        enterprise_account = EnterpriseAccount(
            account_id=account.id,
            username="testuser",
            classification_level=30,
            status="enabled"
        )
        db_session_with_containers.add(enterprise_account)
        db_session_with_containers.flush()

        # Create apps with different classification levels
        app1_id = str(uuid4())
        app2_id = str(uuid4())
        app3_id = str(uuid4())
        app1 = EnterpriseApp(app_id=app1_id, scope="company", classification_level=40)  # Accessible
        app2 = EnterpriseApp(app_id=app2_id, scope="company", classification_level=20)  # Not accessible
        app3 = EnterpriseApp(app_id=app3_id, scope="public", classification_level=10)  # Accessible (public)
        db_session_with_containers.add_all([app1, app2, app3])
        db_session_with_containers.commit()

        # Act
        accessible = PermissionService.filter_accessible_apps(
            account.id,
            [app1_id, app2_id, app3_id]
        )

        # Assert
        assert app1_id in accessible  # Classification level sufficient
        assert app2_id not in accessible  # Classification level too high
        assert app3_id in accessible  # Public scope
