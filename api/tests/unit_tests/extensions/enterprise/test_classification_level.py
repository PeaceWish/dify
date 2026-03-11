"""
Tests for ClassificationLevel model.
"""
import pytest
from extensions.enterprise.models.classification_level import ClassificationLevel


class TestClassificationLevel:
    """Test ClassificationLevel model."""

    def test_create_classification_level(self, db_session):
        """Test creating a classification level."""
        # Arrange
        level = ClassificationLevel(
            tenant_id="test-tenant-id",
            code=10,
            name="机密",
            level=4,
            sort_order=1
        )

        # Act
        db_session.add(level)
        db_session.commit()
        db_session.refresh(level)

        # Assert
        assert level.id is not None
        assert level.code == 10
        assert level.name == "机密"
        assert level.level == 4
        assert level.enabled is True

    def test_classification_level_str_representation(self, db_session):
        """Test string representation of classification level."""
        # Arrange
        level = ClassificationLevel(
            tenant_id="test-tenant-id",
            code=20,
            name="秘密",
            level=3,
            sort_order=2
        )
        db_session.add(level)
        db_session.commit()

        # Act & Assert
        assert str(level) == "秘密(20)"
