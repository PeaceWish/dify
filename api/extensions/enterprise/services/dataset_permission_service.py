"""
Dataset permission service for managing enterprise dataset permissions.
"""
import logging

from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseDataset, EnterpriseDocument

logger = logging.getLogger(__name__)


class DatasetPermissionService:
    """Service for dataset permission management."""

    @classmethod
    def get_dataset_extensions(cls, tenant_id: str) -> list[EnterpriseDataset]:
        """
        Get all enterprise dataset extensions for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of EnterpriseDataset
        """
        # Query through Dify datasets to get tenant's datasets
        from models.model import Dataset

        datasets = (
            db.session.query(EnterpriseDataset)
            .join(Dataset, EnterpriseDataset.dataset_id == Dataset.id)
            .filter(Dataset.tenant_id == tenant_id)
            .all()
        )
        return datasets

    @classmethod
    def get_dataset_extension(cls, dataset_id: str) -> EnterpriseDataset | None:
        """
        Get enterprise dataset extension by Dify dataset ID.

        Args:
            dataset_id: Dify dataset ID

        Returns:
            EnterpriseDataset or None
        """
        return EnterpriseDataset.get_by_dataset_id(dataset_id)

    @classmethod
    def create_dataset_extension(
        cls,
        dataset_id: str,
        classification_level: int = 30
    ) -> EnterpriseDataset:
        """
        Create an enterprise dataset extension.

        Args:
            dataset_id: Dify dataset ID
            classification_level: Security classification level

        Returns:
            Created EnterpriseDataset

        Raises:
            ValueError: If dataset already exists or validation fails
        """
        # Check if extension already exists
        existing = EnterpriseDataset.get_by_dataset_id(dataset_id)
        if existing:
            raise ValueError(f"Enterprise dataset extension for {dataset_id} already exists")

        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        # Create extension
        extension = EnterpriseDataset(
            dataset_id=dataset_id,
            classification_level=classification_level,
            calculated_level=classification_level
        )
        db.session.add(extension)
        db.session.commit()
        db.session.refresh(extension)

        logger.info(f"Created enterprise dataset extension for {dataset_id}")
        return extension

    @classmethod
    def update_dataset_extension(
        cls,
        dataset_id: str,
        classification_level: int | None = None
    ) -> EnterpriseDataset:
        """
        Update an enterprise dataset extension.

        Args:
            dataset_id: Dify dataset ID
            classification_level: New classification level (optional)

        Returns:
            Updated EnterpriseDataset

        Raises:
            ValueError: If dataset not found or validation fails
        """
        extension = EnterpriseDataset.get_by_dataset_id(dataset_id)
        if not extension:
            raise ValueError(f"Enterprise dataset extension for {dataset_id} not found")

        if classification_level is not None:
            valid_levels = [10, 20, 30, 40]
            if classification_level not in valid_levels:
                raise ValueError(
                    f"Invalid classification level {classification_level}. "
                    f"Must be one of {valid_levels}"
                )
            extension.classification_level = classification_level
            # Recalculate the actual level
            extension.recalculate_level()

        db.session.commit()
        db.session.refresh(extension)

        logger.info(f"Updated enterprise dataset extension for {dataset_id}")
        return extension

    @classmethod
    def delete_dataset_extension(cls, dataset_id: str) -> None:
        """
        Delete an enterprise dataset extension.

        Args:
            dataset_id: Dify dataset ID

        Raises:
            ValueError: If dataset not found
        """
        extension = EnterpriseDataset.get_by_dataset_id(dataset_id)
        if not extension:
            raise ValueError(f"Enterprise dataset extension for {dataset_id} not found")

        db.session.delete(extension)
        db.session.commit()

        logger.info(f"Deleted enterprise dataset extension for {dataset_id}")

    @classmethod
    def get_document_extension(cls, document_id: str) -> EnterpriseDocument | None:
        """
        Get enterprise document extension by Dify document ID.

        Args:
            document_id: Dify document ID

        Returns:
            EnterpriseDocument or None
        """
        return EnterpriseDocument.get_by_document_id(document_id)

    @classmethod
    def create_document_extension(
        cls,
        document_id: str,
        classification_level: int = 30
    ) -> EnterpriseDocument:
        """
        Create an enterprise document extension.

        Args:
            document_id: Dify document ID
            classification_level: Security classification level

        Returns:
            Created EnterpriseDocument

        Raises:
            ValueError: If document already exists or validation fails
        """
        # Check if extension already exists
        existing = EnterpriseDocument.get_by_document_id(document_id)
        if existing:
            raise ValueError(f"Enterprise document extension for {document_id} already exists")

        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        # Create extension
        extension = EnterpriseDocument(
            document_id=document_id,
            classification_level=classification_level
        )
        db.session.add(extension)
        db.session.commit()
        db.session.refresh(extension)

        # Recalculate parent dataset level
        from models.model import Document
        doc = db.session.get(Document, document_id)
        if doc and doc.dataset_id:
            dataset_ext = EnterpriseDataset.get_by_dataset_id(doc.dataset_id)
            if dataset_ext:
                dataset_ext.recalculate_level()

        logger.info(f"Created enterprise document extension for {document_id}")
        return extension

    @classmethod
    def update_document_extension(
        cls,
        document_id: str,
        classification_level: int
    ) -> EnterpriseDocument:
        """
        Update an enterprise document extension.

        Args:
            document_id: Dify document ID
            classification_level: New classification level

        Returns:
            Updated EnterpriseDocument

        Raises:
            ValueError: If document not found or validation fails
        """
        extension = EnterpriseDocument.get_by_document_id(document_id)
        if not extension:
            raise ValueError(f"Enterprise document extension for {document_id} not found")

        # Validate classification level
        valid_levels = [10, 20, 30, 40]
        if classification_level not in valid_levels:
            raise ValueError(
                f"Invalid classification level {classification_level}. "
                f"Must be one of {valid_levels}"
            )

        old_level = extension.classification_level
        extension.classification_level = classification_level
        db.session.commit()
        db.session.refresh(extension)

        # Recalculate parent dataset level if level changed
        if old_level != classification_level:
            from models.model import Document
            doc = db.session.get(Document, document_id)
            if doc and doc.dataset_id:
                dataset_ext = EnterpriseDataset.get_by_dataset_id(doc.dataset_id)
                if dataset_ext:
                    dataset_ext.recalculate_level()

        logger.info(f"Updated enterprise document extension for {document_id}")
        return extension

    @classmethod
    def delete_document_extension(cls, document_id: str) -> None:
        """
        Delete an enterprise document extension.

        Args:
            document_id: Dify document ID

        Raises:
            ValueError: If document not found
        """
        extension = EnterpriseDocument.get_by_document_id(document_id)
        if not extension:
            raise ValueError(f"Enterprise document extension for {document_id} not found")

        dataset_id = None
        from models.model import Document
        doc = db.session.get(Document, document_id)
        if doc and doc.dataset_id:
            dataset_id = doc.dataset_id

        db.session.delete(extension)
        db.session.commit()

        # Recalculate parent dataset level
        if dataset_id:
            dataset_ext = EnterpriseDataset.get_by_dataset_id(dataset_id)
            if dataset_ext:
                dataset_ext.recalculate_level()

        logger.info(f"Deleted enterprise document extension for {document_id}")
