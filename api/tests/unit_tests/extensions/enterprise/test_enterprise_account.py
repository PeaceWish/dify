"""
Tests for EnterpriseAccount model.
"""
import pytest
from extensions.enterprise.models.enterprise_account import EnterpriseAccount


class TestEnterpriseAccount:
    """Test EnterpriseAccount model."""

    def test_create_enterprise_account(self, db_session):
        """Test creating an enterprise account."""
        # Arrange & Act
        account = EnterpriseAccount(
            account_id="test-account-id",
            username="zhangsan",
            department_id="dept-001",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account)
        db_session.commit()
        db_session.refresh(account)

        # Assert
        assert account.id is not None
        assert account.account_id == "test-account-id"
        assert account.username == "zhangsan"
        assert account.classification_level == 30
        assert account.status == "enabled"

    def test_username_must_be_unique(self, db_session):
        """Test username uniqueness constraint."""
        # Arrange
        account1 = EnterpriseAccount(
            account_id="account-1",
            username="uniqueuser",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account1)
        db_session.commit()

        # Act
        account2 = EnterpriseAccount(
            account_id="account-2",
            username="uniqueuser",
            classification_level=30,
            status="enabled"
        )
        db_session.add(account2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()
