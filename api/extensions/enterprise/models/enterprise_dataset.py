"""
Enterprise dataset and document extension models.
"""
import sqlalchemy as sa
from sqlalchemy import String, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from .base import TypeBase


class EnterpriseDataset(TypeBase):
    """
    Enterprise dataset extension.

    Extends Dify's Dataset with:
    - classification_level: Base security classification level
    - calculated_level: Actual level (highest of contained documents)
    """
    __tablename__ = "enterprise_datasets"

    dataset_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )
    calculated_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_datasets_classification", "classification_level"),
    )

    def __str__(self) -> str:
        return f"Dataset({self.dataset_id}, level={self.calculated_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "classification_level": self.classification_level,
            "calculated_level": self.calculated_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class EnterpriseDocument(TypeBase):
    """
    Enterprise document extension.

    Extends Dify's Document with classification level.
    """
    __tablename__ = "enterprise_documents"

    document_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    classification_level: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        server_default="30",
        default=30
    )

    __table_args__ = (
        sa.Index("idx_enterprise_documents_classification", "classification_level"),
    )

    def __str__(self) -> str:
        return f"Document({self.document_id}, level={self.classification_level})"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "classification_level": self.classification_level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
