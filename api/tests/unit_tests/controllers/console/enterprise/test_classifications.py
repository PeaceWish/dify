"""
Classification controller tests.
"""
import pytest
from unittest.mock import MagicMock, patch

from controllers.console.enterprise.classifications import (
    ClassificationListResource,
    ClassificationResource,
    ClassificationInitResource,
)


class TestClassificationListResource:
    """Tests for ClassificationListResource."""

    @patch("controllers.console.enterprise.classifications.ClassificationService")
    def test_get_classification_levels_returns_all_levels(self, mock_service):
        """Test GET /classifications returns all classification levels."""
        # Arrange
        mock_level1 = MagicMock()
        mock_level1.level = 10
        mock_level1.name = "机密"

        mock_level2 = MagicMock()
        mock_level2.level = 20
        mock_level2.name = "秘密"

        mock_service.get_all_levels.return_value = [mock_level1, mock_level2]

        resource = ClassificationListResource()

        # Act
        result = resource.get()

        # Assert
        assert result == {"items": [mock_level1, mock_level2]}
        mock_service.get_all_levels.assert_called_once()


class TestClassificationResource:
    """Tests for ClassificationResource."""

    @patch("controllers.console.enterprise.classifications.ClassificationService")
    def test_get_classification_level_returns_level(self, mock_service):
        """Test GET /classifications/<level> returns classification level."""
        # Arrange
        mock_level = MagicMock()
        mock_level.level = 30
        mock_level.name = "内部"

        mock_service.get_level.return_value = mock_level

        resource = ClassificationResource()

        # Act
        result = resource.get(30)

        # Assert
        assert result == mock_level
        mock_service.get_level.assert_called_once_with(30)

    @patch("controllers.console.enterprise.classifications.ClassificationService")
    def test_get_classification_level_returns_404_when_not_found(self, mock_service):
        """Test GET /classifications/<level> returns 404 when not found."""
        # Arrange
        mock_service.get_level.return_value = None

        resource = ClassificationResource()

        # Act & Assert
        with patch("flask.abort") as mock_abort:
            resource.get(99)
            mock_abort.assert_called_once()


class TestClassificationInitResource:
    """Tests for ClassificationInitResource."""

    @patch("controllers.console.enterprise.classifications.ClassificationService")
    def test_post_initializes_default_levels(self, mock_service):
        """Test POST /classifications/initialize initializes default levels."""
        # Arrange
        mock_level1 = MagicMock()
        mock_level1.level = 10
        mock_level1.name = "机密"

        mock_level2 = MagicMock()
        mock_level2.level = 20
        mock_level2.name = "秘密"

        mock_level3 = MagicMock()
        mock_level3.level = 30
        mock_level3.name = "内部"

        mock_level4 = MagicMock()
        mock_level4.level = 40
        mock_level4.name = "非密"

        mock_service.initialize_default_levels.return_value = [
            mock_level1,
            mock_level2,
            mock_level3,
            mock_level4,
        ]

        resource = ClassificationInitResource()

        # Act
        result = resource.post()

        # Assert
        assert result == {"items": [mock_level1, mock_level2, mock_level3, mock_level4]}
        mock_service.initialize_default_levels.assert_called_once()
