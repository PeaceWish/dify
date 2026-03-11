"""
Enterprise app extension and permission models.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseApp(TypeBase):
    """
    Enterprise app extension.

    Extends Dify's App with:
    - scope: Access scope (department/company/public/specified)
    - classification_level: Security classification level
    """
    __tablename__ = "enterprise_apps"

    app_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("apps.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    scope: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="'department'",
        default="department"
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_apps_classification", "classification_level"),
        sa.Index("idx_enterprise_apps_scope", "scope"),
        sa.CheckConstraint(
            "scope IN ('department', 'company', 'public', 'specified')",
            name="check_enterprise_apps_scope"
        ),
    )

    def __str__(self) -> str:
        return f"App({self.app_id}, scope={self.scope}, level={self.classification_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "app_id": self.app_id,
            "scope": self.scope,
            "classification_level": self.classification_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def get_by_app_id(cls, app_id: str) -> "EnterpriseApp | None":
        """Get enterprise app by Dify app ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.app_id == app_id).first()


class EnterpriseAppPermission(TypeBase):
    """
    Enterprise app permission grant.

    Grants explicit access to an app for:
    - A specific account
    - All members of a department
    """
    __tablename__ = "enterprise_app_permissions"

    enterprise_app_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_apps.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    account_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    department_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    granted_by: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False
    )

    __table_args__ = (
        sa.Index("idx_enterprise_app_permissions_app", "enterprise_app_id"),
        sa.Index("idx_enterprise_app_permissions_account", "account_id"),
        sa.Index("idx_enterprise_app_permissions_department", "department_id"),
        sa.UniqueConstraint(
            "enterprise_app_id",
            "account_id",
            "department_id",
            name="unique_enterprise_app_permission"
        ),
        sa.CheckConstraint(
            "(account_id IS NOT NULL AND department_id IS NULL) OR "
            "(account_id IS NULL AND department_id IS NOT NULL)",
            name="check_enterprise_app_permission_target"
        ),
    )

    def __str__(self) -> str:
        target = self.account_id or self.department_id
        return f"Permission({self.enterprise_app_id} -> {target})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "enterprise_app_id": self.enterprise_app_id,
            "account_id": self.account_id,
            "department_id": self.department_id,
            "granted_by": self.granted_by,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

    @property
    def target_type(self) -> str | None:
        """Get the type of permission target."""
        return "account" if self.account_id else "department" if self.department_id else None
