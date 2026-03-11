"""
Tests for EnterpriseApp and EnterpriseAppPermission models.
"""
import pytest
from extensions.enterprise.models.enterprise_app import EnterpriseApp, EnterpriseAppPermission


class TestEnterpriseApp:
    """Test EnterpriseApp model."""

    def test_create_enterprise_app(self, db_session):
        """Test creating an enterprise app."""
        # Arrange & Act
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="department",
            classification_level=30
        )
        db_session.add(app)
        db_session.commit()
        db_session.refresh(app)

        # Assert
        assert app.id is not None
        assert app.app_id == "test-app-id"
        assert app.scope == "department"
        assert app.classification_level == 30

    def test_app_scope_validation(self, db_session):
        """Test valid app scopes."""
        # Arrange
        valid_scopes = ["department", "company", "public", "specified"]

        # Act & Assert
        for scope in valid_scopes:
            app = EnterpriseApp(
                app_id=f"app-{scope}",
                scope=scope,
                classification_level=30
            )
            db_session.add(app)
            db_session.commit()


class TestEnterpriseAppPermission:
    """Test EnterpriseAppPermission model."""

    def test_grant_permission_to_account(self, db_session):
        """Test granting permission to an account."""
        # Arrange
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.flush()

        # Act
        permission = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            account_id="account-123",
            granted_by="admin-456"
        )
        db_session.add(permission)
        db_session.commit()
        db_session.refresh(permission)

        # Assert
        assert permission.id is not None
        assert permission.enterprise_app_id == app.id
        assert permission.account_id == "account-123"
        assert permission.department_id is None

    def test_grant_permission_to_department(self, db_session):
        """Test granting permission to a department."""
        # Arrange
        app = EnterpriseApp(
            app_id="test-app-id",
            scope="specified",
            classification_level=10
        )
        db_session.add(app)
        db_session.flush()

        # Act
        permission = EnterpriseAppPermission(
            enterprise_app_id=app.id,
            department_id="dept-123",
            granted_by="admin-456"
        )
        db_session.add(permission)
        db_session.commit()
        db_session.refresh(permission)

        # Assert
        assert permission.department_id == "dept-123"
        assert permission.account_id is None
