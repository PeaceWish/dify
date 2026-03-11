"""
Enterprise account extension model.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from .base import TypeBase


class EnterpriseAccount(TypeBase):
    """
    Enterprise account extension.

    Extends Dify's Account with:
    - username: Globally unique username
    - department_id: Department membership
    - classification_level: Security classification level
    - status: Account status (enabled/disabled)
    - external_id: External system user ID for sync
    """
    __tablename__ = "enterprise_accounts"

    account_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    username: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True
    )
    department_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default="'enabled'",
        default="enabled"
    )
    external_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True
    )
    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_accounts_username", "username"),
        sa.Index("idx_enterprise_accounts_department", "department_id"),
        sa.Index("idx_enterprise_accounts_classification", "classification_level"),
        sa.Index("idx_enterprise_accounts_external_id", "external_id"),
        sa.CheckConstraint(
            "status IN ('enabled', 'disabled')",
            name="check_enterprise_accounts_status"
        ),
    )

    def __str__(self) -> str:
        return f"{self.username} ({self.status})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "account_id": self.account_id,
            "username": self.username,
            "department_id": self.department_id,
            "classification_level": self.classification_level,
            "status": self.status,
            "external_id": self.external_id,
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @property
    def is_enabled(self) -> bool:
        """Check if account is enabled."""
        return self.status == "enabled"

    @classmethod
    def get_by_account_id(cls, account_id: str) -> "EnterpriseAccount | None":
        """Get enterprise account by Dify account ID."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.account_id == account_id).first()

    @classmethod
    def get_by_username(cls, username: str) -> "EnterpriseAccount | None":
        """Get enterprise account by username."""
        from extensions.ext_database import db
        return db.session.query(cls).filter(cls.username == username).first()
