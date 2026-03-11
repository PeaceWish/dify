"""
Classification level model.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class ClassificationLevel(TypeBase):
    """
    Classification level (密级) configuration.

    密级编码规范（数值越小密级越高）:
    - 10: 机密 (Confidential) - level 4
    - 20: 秘密 (Secret) - level 3
    - 30: 内部 (Internal) - level 2
    - 40: 非密 (Unclassified) - level 1
    """
    __tablename__ = "enterprise_classification_levels"

    tenant_id: Mapped[str] = mapped_column(
        String(36),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    code: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        unique=True
    )
    name: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    level: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        default=True
    )

    __table_args__ = (
        sa.Index("idx_enterprise_classification_levels_tenant", "tenant_id"),
    )

    def __str__(self) -> str:
        return f"{self.name}({self.code})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "code": self.code,
            "name": self.name,
            "level": self.level,
            "sort_order": self.sort_order,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
