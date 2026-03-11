"""
Tests for EnterpriseDataset and EnterpriseDocument models.
"""
import pytest
from extensions.enterprise.models.enterprise_dataset import EnterpriseDataset, EnterpriseDocument


class TestEnterpriseDataset:
    """Test EnterpriseDataset model."""

    def test_create_enterprise_dataset(self, db_session):
        """Test creating an enterprise dataset."""
        # Arrange & Act
        dataset = EnterpriseDataset(
            dataset_id="test-dataset-id",
            classification_level=30,
            calculated_level=30
        )
        db_session.add(dataset)
        db_session.commit()
        db_session.refresh(dataset)

        # Assert
        assert dataset.id is not None
        assert dataset.dataset_id == "test-dataset-id"
        assert dataset.classification_level == 30
        assert dataset.calculated_level == 30

    def test_dataset_id_must_be_unique(self, db_session):
        """Test dataset_id uniqueness constraint."""
        # Arrange
        dataset1 = EnterpriseDataset(
            dataset_id="same-dataset-id",
            classification_level=30,
            calculated_level=30
        )
        db_session.add(dataset1)
        db_session.commit()

        # Act
        dataset2 = EnterpriseDataset(
            dataset_id="same-dataset-id",
            classification_level=20,
            calculated_level=20
        )
        db_session.add(dataset2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()


class TestEnterpriseDocument:
    """Test EnterpriseDocument model."""

    def test_create_enterprise_document(self, db_session):
        """Test creating an enterprise document."""
        # Arrange & Act
        doc = EnterpriseDocument(
            document_id="test-doc-id",
            classification_level=20
        )
        db_session.add(doc)
        db_session.commit()
        db_session.refresh(doc)

        # Assert
        assert doc.id is not None
        assert doc.document_id == "test-doc-id"
        assert doc.classification_level == 20

    def test_document_id_must_be_unique(self, db_session):
        """Test document_id uniqueness constraint."""
        # Arrange
        doc1 = EnterpriseDocument(
            document_id="same-doc-id",
            classification_level=30
        )
        db_session.add(doc1)
        db_session.commit()

        # Act
        doc2 = EnterpriseDocument(
            document_id="same-doc-id",
            classification_level=20
        )
        db_session.add(doc2)

        # Assert
        with pytest.raises(Exception):
            db_session.commit()
