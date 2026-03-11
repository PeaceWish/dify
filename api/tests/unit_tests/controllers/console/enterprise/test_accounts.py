"""
Account controller tests.
"""
import pytest
from unittest.mock import MagicMock, patch

from controllers.console.enterprise.accounts import (
    AccountListResource,
    CurrentAccountResource,
    AccountDepartmentResource,
    AccountClassificationResource,
    AccountStatusResource,
)


class TestAccountListResource:
    """Tests for AccountListResource."""

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_get_accounts_by_department_returns_accounts(self, mock_service):
        """Test GET /accounts/<department_id> returns accounts in department."""
        # Arrange
        mock_account1 = MagicMock()
        mock_account1.id = "account-1"
        mock_account1.username = "user1"

        mock_account2 = MagicMock()
        mock_account2.id = "account-2"
        mock_account2.username = "user2"

        mock_service.get_accounts_by_department.return_value = [
            mock_account1,
            mock_account2,
        ]

        resource = AccountListResource()

        # Act
        result = resource.get("dept-123")

        # Assert
        assert result == {"items": [mock_account1, mock_account2]}
        mock_service.get_accounts_by_department.assert_called_once_with("dept-123")


class TestCurrentAccountResource:
    """Tests for CurrentAccountResource."""

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_get_current_account_returns_details(self, mock_service):
        """Test GET /accounts/current returns current user's account details."""
        # Arrange
        mock_user = MagicMock()
        mock_user.id = "account-123"

        mock_details = {"id": "account-123", "username": "testuser"}
        mock_service.get_account_with_details.return_value = mock_details

        resource = CurrentAccountResource()

        # Act
        with patch("libs.login.current_user") as mock_current_user:
            mock_current_user._get_current_object.return_value = mock_user
            result = resource.get()

        # Assert
        assert result == mock_details
        mock_service.get_account_with_details.assert_called_once_with("account-123")

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_get_current_account_returns_404_when_not_found(self, mock_service):
        """Test GET /accounts/current returns 404 when account not found."""
        # Arrange
        mock_user = MagicMock()
        mock_user.id = "account-123"

        mock_service.get_account_with_details.return_value = None

        resource = CurrentAccountResource()

        # Act & Assert
        with patch("libs.login.current_user") as mock_current_user:
            mock_current_user._get_current_object.return_value = mock_user
            with patch("flask.abort") as mock_abort:
                resource.get()
                mock_abort.assert_called_once()


class TestAccountDepartmentResource:
    """Tests for AccountDepartmentResource."""

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_put_assigns_department_to_account(self, mock_service):
        """Test PUT /accounts/<id>/department assigns department."""
        # Arrange
        mock_request = MagicMock()
        mock_request.get_json.return_value = {"department_id": "dept-123"}

        mock_account = MagicMock()
        mock_account.department_id = "dept-123"
        mock_service.assign_department.return_value = mock_account

        resource = AccountDepartmentResource()

        # Act
        with patch("flask.request", mock_request):
            result = resource.put("account-123")

        # Assert
        assert result == mock_account
        mock_service.assign_department.assert_called_once_with("account-123", "dept-123")

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_put_returns_400_when_department_id_missing(self, mock_service):
        """Test PUT /accounts/<id>/department returns 400 when department_id missing."""
        # Arrange
        mock_request = MagicMock()
        mock_request.get_json.return_value = {}

        resource = AccountDepartmentResource()

        # Act & Assert
        with patch("flask.request", mock_request):
            with patch("flask.abort") as mock_abort:
                resource.put("account-123")
                mock_abort.assert_called_once()

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_delete_removes_department_from_account(self, mock_service):
        """Test DELETE /accounts/<id>/department removes department."""
        # Arrange
        mock_account = MagicMock()
        mock_account.department_id = None
        mock_service.remove_department.return_value = mock_account

        resource = AccountDepartmentResource()

        # Act
        result = resource.delete("account-123")

        # Assert
        assert result == mock_account
        mock_service.remove_department.assert_called_once_with("account-123")


class TestAccountClassificationResource:
    """Tests for AccountClassificationResource."""

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_put_sets_classification_level(self, mock_service):
        """Test PUT /accounts/<id>/classification sets classification level."""
        # Arrange
        mock_request = MagicMock()
        mock_request.get_json.return_value = {"classification_level": 20}

        mock_account = MagicMock()
        mock_account.classification_level = 20
        mock_service.set_classification_level.return_value = mock_account

        resource = AccountClassificationResource()

        # Act
        with patch("flask.request", mock_request):
            result = resource.put("account-123")

        # Assert
        assert result == mock_account
        mock_service.set_classification_level.assert_called_once_with(
            "account-123", 20
        )

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_put_returns_400_when_classification_level_missing(self, mock_service):
        """Test PUT returns 400 when classification_level missing."""
        # Arrange
        mock_request = MagicMock()
        mock_request.get_json.return_value = {}

        resource = AccountClassificationResource()

        # Act & Assert
        with patch("flask.request", mock_request):
            with patch("flask.abort") as mock_abort:
                resource.put("account-123")
                mock_abort.assert_called_once()


class TestAccountStatusResource:
    """Tests for AccountStatusResource."""

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_post_enables_account(self, mock_service):
        """Test POST /accounts/<id>/status enables account."""
        # Arrange
        mock_account = MagicMock()
        mock_account.status = "enabled"
        mock_service.enable_account.return_value = mock_account

        resource = AccountStatusResource()

        # Act
        result = resource.post("account-123")

        # Assert
        assert result == mock_account
        mock_service.enable_account.assert_called_once_with("account-123")

    @patch("controllers.console.enterprise.accounts.AccountService")
    def test_delete_disables_account(self, mock_service):
        """Test DELETE /accounts/<id>/status disables account."""
        # Arrange
        mock_account = MagicMock()
        mock_account.status = "disabled"
        mock_service.disable_account.return_value = mock_account

        resource = AccountStatusResource()

        # Act
        result = resource.delete("account-123")

        # Assert
        assert result == mock_account
        mock_service.disable_account.assert_called_once_with("account-123")
