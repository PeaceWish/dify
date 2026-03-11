"""
Enterprise account service for managing enterprise account extensions.
"""
import logging
from typing import Any

from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseAccount, EnterpriseDepartment, ClassificationLevel
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError, InvalidDepartmentMoveError

logger = logging.getLogger(__name__)


class AccountService:
    """Service for enterprise account management."""

    @classmethod
    def get_account_by_id(cls, account_id: str) -> EnterpriseAccount | None:
        """
        Get enterprise account by Dify account ID.

        Args:
            account_id: Dify account ID

        Returns:
            EnterpriseAccount or None if not found
        """
        return EnterpriseAccount.get_by_account_id(account_id)

    @classmethod
    def get_account_by_username(cls, username: str) -> EnterpriseAccount | None:
        """
        Get enterprise account by username.

        Args:
            username: Username

        Returns:
            EnterpriseAccount or None if not found
        """
        return EnterpriseAccount.get_by_username(username)

    @classmethod
    def assign_department(
        cls,
        account_id: str,
        department_id: str
    ) -> EnterpriseAccount:
        """
        Assign an account to a department.

        Args:
            account_id: Dify account ID
            department_id: Department ID

        Returns:
            Updated EnterpriseAccount

        Raises:
            DepartmentNotFoundError: If department not found
        """
        # Verify department exists
        department = db.session.get(EnterpriseDepartment, department_id)
        if not department:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        # Get or create enterprise account
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            from models.account import Account
            dify_account = db.session.get(Account, account_id)
            if not dify_account:
                raise ValueError(f"Dify account {account_id} not found")

            account = EnterpriseAccount(
                account_id=account_id,
                username=dify_account.email or account_id,
                classification_level=30,  # Default to INTERNAL
                status="enabled"
            )
            db.session.add(account)

        # Update department
        account.department_id = department_id
        db.session.commit()
        db.session.refresh(account)

        logger.info(f"Assigned account {account_id} to department {department_id}")
        return account

    @classmethod
    def remove_department(cls, account_id: str) -> EnterpriseAccount:
        """
        Remove department assignment from an account.

        Args:
            account_id: Dify account ID

        Returns:
            Updated EnterpriseAccount

        Raises:
            ValueError: If account not found
        """
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            raise ValueError(f"Enterprise account {account_id} not found")

        account.department_id = None
        db.session.commit()
        db.session.refresh(account)

        logger.info(f"Removed department from account {account_id}")
        return account

    @classmethod
    def set_classification_level(
        cls,
        account_id: str,
        classification_level: int
    ) -> EnterpriseAccount:
        """
        Set classification level for an account.

        Args:
            account_id: Dify account ID
            classification_level: Classification level (10-40)

        Returns:
            Updated EnterpriseAccount

        Raises:
            ValueError: If account not found or classification level is invalid
        """
        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            raise ValueError(f"Enterprise account {account_id} not found")

        account.classification_level = classification_level
        db.session.commit()
        db.session.refresh(account)

        logger.info(
            f"Set classification level for account {account_id} to {classification_level}"
        )
        return account

    @classmethod
    def enable_account(cls, account_id: str) -> EnterpriseAccount:
        """
        Enable an enterprise account.

        Args:
            account_id: Dify account ID

        Returns:
            Updated EnterpriseAccount

        Raises:
            ValueError: If account not found
        """
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            raise ValueError(f"Enterprise account {account_id} not found")

        account.status = "enabled"
        db.session.commit()
        db.session.refresh(account)

        logger.info(f"Enabled account {account_id}")
        return account

    @classmethod
    def disable_account(cls, account_id: str) -> EnterpriseAccount:
        """
        Disable an enterprise account.

        Args:
            account_id: Dify account ID

        Returns:
            Updated EnterpriseAccount

        Raises:
            ValueError: If account not found
        """
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            raise ValueError(f"Enterprise account {account_id} not found")

        account.status = "disabled"
        db.session.commit()
        db.session.refresh(account)

        logger.info(f"Disabled account {account_id}")
        return account

    @classmethod
    def get_accounts_by_department(cls, department_id: str) -> list[EnterpriseAccount]:
        """
        Get all accounts in a department.

        Args:
            department_id: Department ID

        Returns:
            List of EnterpriseAccount
        """
        return db.session.query(EnterpriseAccount).filter(
            EnterpriseAccount.department_id == department_id
        ).all()

    @classmethod
    def get_accounts_by_department_tree(cls, department_id: str) -> list[EnterpriseAccount]:
        """
        Get all accounts in a department and its sub-departments.

        Args:
            department_id: Department ID

        Returns:
            List of EnterpriseAccount
        """
        # Get the department
        department = db.session.get(EnterpriseDepartment, department_id)
        if not department:
            return []

        # Get all sub-departments using materialized path
        subdepartments = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.path.like(f"{department.path}%")
        ).all()

        subdept_ids = [d.id for d in subdepartments]

        # Get all accounts in these departments
        return db.session.query(EnterpriseAccount).filter(
            EnterpriseAccount.department_id.in_(subdept_ids)
        ).all()

    @classmethod
    def create_account(
        cls,
        account_id: str,
        username: str,
        department_id: str | None = None,
        classification_level: int = 30,
        external_id: str | None = None
    ) -> EnterpriseAccount:
        """
        Create an enterprise account extension.

        Args:
            account_id: Dify account ID
            username: Username
            department_id: Department ID (optional)
            classification_level: Classification level (default: 30)
            external_id: External system ID (optional)

        Returns:
            Created EnterpriseAccount

        Raises:
            ValueError: If account already exists or validation fails
            DepartmentNotFoundError: If department not found
        """
        # Check if account already exists
        existing = EnterpriseAccount.get_by_account_id(account_id)
        if existing:
            raise ValueError(f"Enterprise account {account_id} already exists")

        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        # Verify department if provided
        if department_id:
            department = db.session.get(EnterpriseDepartment, department_id)
            if not department:
                raise DepartmentNotFoundError(f"Department {department_id} not found")

        # Create account
        account = EnterpriseAccount(
            account_id=account_id,
            username=username,
            department_id=department_id,
            classification_level=classification_level,
            external_id=external_id,
            status="enabled"
        )
        db.session.add(account)
        db.session.commit()
        db.session.refresh(account)

        logger.info(f"Created enterprise account {username} for {account_id}")
        return account

    @classmethod
    def delete_account(cls, account_id: str) -> None:
        """
        Delete an enterprise account extension.

        Args:
            account_id: Dify account ID

        Raises:
            ValueError: If account not found
        """
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            raise ValueError(f"Enterprise account {account_id} not found")

        db.session.delete(account)
        db.session.commit()

        logger.info(f"Deleted enterprise account {account_id}")

    @classmethod
    def get_account_with_details(cls, account_id: str) -> dict[str, Any] | None:
        """
        Get enterprise account with department and classification details.

        Args:
            account_id: Dify account ID

        Returns:
            Dictionary with account details or None
        """
        account = EnterpriseAccount.get_by_account_id(account_id)
        if not account:
            return None

        result = account.to_dict()

        # Add department details
        if account.department_id:
            department = db.session.get(EnterpriseDepartment, account.department_id)
            if department:
                result["department"] = {
                    "id": department.id,
                    "name": department.name,
                    "path": department.path,
                    "level": department.level
                }

        # Add classification level details
        classification = db.session.get(ClassificationLevel, account.classification_level)
        if classification:
            result["classification"] = {
                "level": classification.level,
                "name": classification.name,
                "description": classification.description
            }

        return result
