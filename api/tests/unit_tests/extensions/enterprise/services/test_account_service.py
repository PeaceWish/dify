"""
Account service tests.
"""
import pytest
from unittest.mock import MagicMock, patch

from extensions.enterprise.services.account_service import AccountService
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError
from extensions.enterprise.models import EnterpriseAccount, EnterpriseDepartment


class TestAccountService:
    """Tests for AccountService."""

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    def test_get_account_by_id_returns_account(self, mock_model):
        """Test get_account_by_id returns account when found."""
        # Arrange
        mock_account = MagicMock()
        mock_account.id = "account-123"
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        result = AccountService.get_account_by_id("account-123")

        # Assert
        assert result == mock_account
        mock_model.get_by_account_id.assert_called_once_with("account-123")

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    def test_get_account_by_id_returns_none_when_not_found(self, mock_model):
        """Test get_account_by_id returns None when not found."""
        # Arrange
        mock_model.get_by_account_id.return_value = None

        # Act
        result = AccountService.get_account_by_id("nonexistent")

        # Assert
        assert result is None

    @patch("extensions.enterprise.services.account_service.db")
    def test_assign_department_assigns_department_to_account(self, mock_db):
        """Test assign_department updates account's department."""
        # Arrange
        mock_department = MagicMock()
        mock_department.id = "dept-123"

        mock_account = MagicMock()
        mock_account.account_id = "account-123"
        mock_account.department_id = None

        mock_db.session.get.side_effect = [mock_department, mock_account]

        # Act
        result = AccountService.assign_department("account-123", "dept-123")

        # Assert
        assert result.department_id == "dept-123"
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.db")
    def test_assign_department_raises_when_department_not_found(self, mock_db):
        """Test assign_department raises DepartmentNotFoundError."""
        # Arrange
        mock_db.session.get.return_value = None

        # Act & Assert
        with pytest.raises(DepartmentNotFoundError):
            AccountService.assign_department("account-123", "nonexistent-dept")

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_assign_department_creates_enterprise_account_if_not_exists(
        self, mock_db, mock_model
    ):
        """Test assign_department creates EnterpriseAccount if not exists."""
        # Arrange
        mock_department = MagicMock()
        mock_department.id = "dept-123"

        mock_dify_account = MagicMock()
        mock_dify_account.email = "user@example.com"

        mock_db.session.get.side_effect = [mock_department, None, mock_dify_account]
        mock_model.get_by_account_id.return_value = None

        # Act
        result = AccountService.assign_department("account-123", "dept-123")

        # Assert
        mock_db.session.add.assert_called_once()
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_remove_department_removes_department_from_account(self, mock_db, mock_model):
        """Test remove_department sets department_id to None."""
        # Arrange
        mock_account = MagicMock()
        mock_account.department_id = "dept-123"
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        result = AccountService.remove_department("account-123")

        # Assert
        assert result.department_id is None
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_set_classification_level_updates_level(self, mock_db, mock_model):
        """Test set_classification_level updates classification level."""
        # Arrange
        mock_account = MagicMock()
        mock_account.classification_level = 30
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        result = AccountService.set_classification_level("account-123", 20)

        # Assert
        assert result.classification_level == 20
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    def test_set_classification_level_raises_for_invalid_level(self, mock_model):
        """Test set_classification_level raises for invalid level."""
        # Arrange
        mock_account = MagicMock()
        mock_model.get_by_account_id.return_value = mock_account

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid classification level"):
            AccountService.set_classification_level("account-123", 99)

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_enable_account_enables_account(self, mock_db, mock_model):
        """Test enable_account sets status to enabled."""
        # Arrange
        mock_account = MagicMock()
        mock_account.status = "disabled"
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        result = AccountService.enable_account("account-123")

        # Assert
        assert result.status == "enabled"
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_disable_account_disables_account(self, mock_db, mock_model):
        """Test disable_account sets status to disabled."""
        # Arrange
        mock_account = MagicMock()
        mock_account.status = "enabled"
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        result = AccountService.disable_account("account-123")

        # Assert
        assert result.status == "disabled"
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.db")
    def test_get_accounts_by_department_returns_accounts(self, mock_db):
        """Test get_accounts_by_department returns accounts in department."""
        # Arrange
        mock_account1 = MagicMock()
        mock_account1.id = "account-1"
        mock_account2 = MagicMock()
        mock_account2.id = "account-2"

        mock_query = MagicMock()
        mock_query.filter.return_value.all.return_value = [mock_account1, mock_account2]
        mock_db.session.query.return_value = mock_query

        # Act
        result = AccountService.get_accounts_by_department("dept-123")

        # Assert
        assert len(result) == 2
        assert result[0].id == "account-1"
        assert result[1].id == "account-2"

    @patch("extensions.enterprise.services.account_service.db")
    def test_get_accounts_by_department_tree_includes_subdepartments(self, mock_db):
        """Test get_accounts_by_department_tree includes subdepartments."""
        # Arrange
        mock_department = MagicMock()
        mock_department.path = "/dept-123/"

        mock_subdept = MagicMock()
        mock_subdept.id = "dept-456"

        mock_account = MagicMock()
        mock_account.id = "account-1"

        mock_db.session.get.return_value = mock_department
        mock_db.session.query.return_value.filter.return_value.all.return_value = [
            mock_department,
            mock_subdept,
        ]
        mock_db.session.query.return_value.filter.return_value.filter.return_value.all.return_value = [
            mock_account
        ]

        # Act
        result = AccountService.get_accounts_by_department_tree("dept-123")

        # Assert
        assert len(result) == 1
        assert result[0].id == "account-1"

    @patch("extensions.enterprise.services.account_service.db")
    def test_create_account_creates_new_account(self, mock_db):
        """Test create_account creates new enterprise account."""
        # Arrange
        mock_department = MagicMock()
        mock_db.session.get.return_value = mock_department

        with patch(
            "extensions.enterprise.services.account_service.EnterpriseAccount.get_by_account_id"
        ) as mock_get:
            mock_get.return_value = None

            # Act
            result = AccountService.create_account(
                account_id="account-123",
                username="testuser",
                department_id="dept-123",
                classification_level=30,
            )

            # Assert
            mock_db.session.add.assert_called_once()
            mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    def test_create_account_raises_when_exists(self, mock_model):
        """Test create_account raises when account already exists."""
        # Arrange
        mock_account = MagicMock()
        mock_model.get_by_account_id.return_value = mock_account

        # Act & Assert
        with pytest.raises(ValueError, match="already exists"):
            AccountService.create_account("account-123", "testuser")

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_delete_account_deletes_account(self, mock_db, mock_model):
        """Test delete_account deletes enterprise account."""
        # Arrange
        mock_account = MagicMock()
        mock_model.get_by_account_id.return_value = mock_account

        # Act
        AccountService.delete_account("account-123")

        # Assert
        mock_db.session.delete.assert_called_once_with(mock_account)
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.account_service.EnterpriseAccount")
    @patch("extensions.enterprise.services.account_service.db")
    def test_get_account_with_details_returns_full_details(self, mock_db, mock_model):
        """Test get_account_with_details returns account with department and classification."""
        # Arrange
        mock_account = MagicMock()
        mock_account.to_dict.return_value = {
            "id": "account-123",
            "account_id": "account-123",
            "username": "testuser",
            "department_id": "dept-123",
            "classification_level": 30,
        }

        mock_department = MagicMock()
        mock_department.id = "dept-123"
        mock_department.name = "Engineering"
        mock_department.path = "/dept-123/"
        mock_department.level = 0

        mock_classification = MagicMock()
        mock_classification.level = 30
        mock_classification.name = "内部"
        mock_classification.description = "Internal"

        mock_model.get_by_account_id.return_value = mock_account
        mock_db.session.get.side_effect = [mock_department, mock_classification]

        # Act
        result = AccountService.get_account_with_details("account-123")

        # Assert
        assert result is not None
        assert result["department"]["name"] == "Engineering"
        assert result["classification"]["name"] == "内部"
