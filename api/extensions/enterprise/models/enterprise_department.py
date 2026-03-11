"""
Enterprise department model with tree structure.
"""
import sqlalchemy as sa
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseDepartment(TypeBase):
    """
    Enterprise department with tree structure.

    Uses materialized path pattern for efficient subtree queries.
    """
    __tablename__ = "enterprise_departments"

    tenant_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    parent_id: Mapped[str | None] = mapped_column(
        sa.String(36),
        sa.ForeignKey("enterprise_departments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )
    path: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        index=True
    )
    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        default=0
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        default=0
    )
    external_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_departments_tenant", "tenant_id"),
        sa.Index("idx_enterprise_departments_parent", "parent_id"),
        sa.Index("idx_enterprise_departments_path", "path"),
        sa.Index("idx_enterprise_departments_external_id", "external_id"),
    )

    def __str__(self) -> str:
        indent = "  " * self.level
        return f"{indent}{self.name}"

    def to_dict(self, include_children: bool = False) -> dict:
        """Convert to dictionary."""
        data = {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "parent_id": self.parent_id,
            "name": self.name,
            "path": self.path,
            "level": self.level,
            "sort_order": self.sort_order,
            "external_id": self.external_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        if include_children:
            data["children"] = []
        return data

    @property
    def is_root(self) -> bool:
        """Check if this is a root department."""
        return self.parent_id is None
