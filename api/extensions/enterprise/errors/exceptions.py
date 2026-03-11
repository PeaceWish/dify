"""
Enterprise extension exceptions.
"""
from typing import Any


class EnterpriseError(Exception):
    """Base exception for enterprise extension."""
    code = "enterprise_error"
    http_status = 500

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details
        }


class AccountNotFoundError(EnterpriseError):
    """Enterprise account not found."""
    code = "account_not_found"
    http_status = 404


class DuplicateUsernameError(EnterpriseError):
    """Username already exists."""
    code = "duplicate_username"
    http_status = 409


class PermissionDeniedError(EnterpriseError):
    """Permission denied."""
    code = "permission_denied"
    http_status = 403


class InvalidClassificationLevelError(EnterpriseError):
    """Invalid classification level."""
    code = "invalid_classification_level"
    http_status = 400


class DepartmentNotFoundError(EnterpriseError):
    """Department not found."""
    code = "department_not_found"
    http_status = 404


class InvalidDepartmentMoveError(EnterpriseError):
    """Invalid department move operation."""
    code = "invalid_department_move"
    http_status = 400
