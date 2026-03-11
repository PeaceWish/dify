"""
Classification service tests.
"""
import pytest
from unittest.mock import MagicMock, patch

from extensions.enterprise.services.classification_service import ClassificationService
from extensions.enterprise.models import ClassificationLevel


class TestClassificationService:
    """Tests for ClassificationService."""

    @patch("extensions.enterprise.services.classification_service.db")
    def test_get_all_levels_returns_ordered_levels(self, mock_db):
        """Test get_all_levels returns levels ordered by level."""
        # Arrange
        mock_level1 = MagicMock()
        mock_level1.level = 10
        mock_level2 = MagicMock()
        mock_level2.level = 20

        mock_query = MagicMock()
        mock_query.order_by.return_value.all.return_value = [mock_level1, mock_level2]
        mock_db.session.query.return_value = mock_query

        # Act
        result = ClassificationService.get_all_levels()

        # Assert
        assert len(result) == 2
        assert result[0].level == 10
        assert result[1].level == 20

    @patch("extensions.enterprise.services.classification_service.db")
    def test_get_level_returns_level_by_value(self, mock_db):
        """Test get_level returns level by value."""
        # Arrange
        mock_level = MagicMock()
        mock_level.level = 30
        mock_db.session.get.return_value = mock_level

        # Act
        result = ClassificationService.get_level(30)

        # Assert
        assert result == mock_level
        mock_db.session.get.assert_called_once_with(ClassificationLevel, 30)

    @patch("extensions.enterprise.services.classification_service.db")
    def test_get_level_returns_none_when_not_found(self, mock_db):
        """Test get_level returns None when not found."""
        # Arrange
        mock_db.session.get.return_value = None

        # Act
        result = ClassificationService.get_level(99)

        # Assert
        assert result is None

    @patch("extensions.enterprise.services.classification_service.db")
    def test_get_level_by_name_returns_level(self, mock_db):
        """Test get_level_by_name returns level by name."""
        # Arrange
        mock_level = MagicMock()
        mock_level.name = "内部"

        mock_query = MagicMock()
        mock_query.filter.return_value.first.return_value = mock_level
        mock_db.session.query.return_value = mock_query

        # Act
        result = ClassificationService.get_level_by_name("内部")

        # Assert
        assert result == mock_level

    def test_can_access_returns_true_for_sufficient_level(self):
        """Test can_access returns True when account level >= resource level."""
        # Act & Assert
        assert ClassificationService.can_access(30, 30) is True  # Same level
        assert ClassificationService.can_access(40, 30) is True  # Higher account level
        assert ClassificationService.can_access(30, 20) is True  # Lower resource level

    def test_can_access_returns_false_for_insufficient_level(self):
        """Test can_access returns False when account level < resource level."""
        # Act & Assert
        assert ClassificationService.can_access(20, 30) is False  # Higher resource level

    @patch("extensions.enterprise.services.classification_service.db")
    def test_initialize_default_levels_creates_levels(self, mock_db):
        """Test initialize_default_levels creates default levels."""
        # Arrange
        mock_db.session.get.return_value = None

        # Act
        result = ClassificationService.initialize_default_levels()

        # Assert
        assert len(result) == 4
        assert mock_db.session.add.call_count == 4
        mock_db.session.commit.assert_called_once()

    @patch("extensions.enterprise.services.classification_service.db")
    def test_initialize_default_levels_skips_existing(self, mock_db):
        """Test initialize_default_levels skips existing levels."""
        # Arrange
        mock_existing = MagicMock()
        mock_existing.level = 10
        mock_db.session.get.return_value = mock_existing

        # Act
        result = ClassificationService.initialize_default_levels()

        # Assert
        assert len(result) == 4
        mock_db.session.add.assert_not_called()

    def test_get_level_description_returns_description(self):
        """Test get_level_description returns description."""
        # Arrange
        mock_level = MagicMock()
        mock_level.description = "Internal classification"
        with patch.object(
            ClassificationService, "get_level", return_value=mock_level
        ):
            # Act
            result = ClassificationService.get_level_description(30)

            # Assert
            assert result == "Internal classification"

    def test_get_level_description_returns_none_when_not_found(self):
        """Test get_level_description returns None when not found."""
        # Arrange
        with patch.object(ClassificationService, "get_level", return_value=None):
            # Act
            result = ClassificationService.get_level_description(99)

            # Assert
            assert result is None

    def test_validate_level_returns_true_for_valid_level(self):
        """Test validate_level returns True for valid levels."""
        # Arrange
        with patch.object(ClassificationService, "get_level", return_value=MagicMock()):
            # Act & Assert
            assert ClassificationService.validate_level(10) is True
            assert ClassificationService.validate_level(20) is True
            assert ClassificationService.validate_level(30) is True
            assert ClassificationService.validate_level(40) is True

    def test_validate_level_returns_false_for_invalid_level(self):
        """Test validate_level returns False for invalid levels."""
        # Arrange
        with patch.object(ClassificationService, "get_level", return_value=None):
            # Act & Assert
            assert ClassificationService.validate_level(99) is False

    def test_get_min_level_for_resource_returns_level(self):
        """Test get_min_level_for_resource returns the required level."""
        # Act
        result = ClassificationService.get_min_level_for_resource(20)

        # Assert
        assert result == 20


class TestClassificationServiceConstants:
    """Tests for ClassificationService constants."""

    def test_constants_are_defined(self):
        """Test that classification level constants are defined correctly."""
        assert ClassificationService.LEVEL_CONFIDENTIAL == 10
        assert ClassificationService.LEVEL_SECRET == 20
        assert ClassificationService.LEVEL_INTERNAL == 30
        assert ClassificationService.LEVEL_UNCLASSIFIED == 40
