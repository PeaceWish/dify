"""
Classification level service for managing security classification levels.
"""
import logging
from typing import Any

from extensions.ext_database import db
from extensions.enterprise.models import ClassificationLevel

logger = logging.getLogger(__name__)


class ClassificationService:
    """Service for classification level management."""

    # Standard classification levels
    LEVEL_CONFIDENTIAL = 10  # 机密
    LEVEL_SECRET = 20  # 秘密
    LEVEL_INTERNAL = 30  # 内部
    LEVEL_UNCLASSIFIED = 40  # 非密

    @classmethod
    def get_all_levels(cls) -> list[ClassificationLevel]:
        """
        Get all classification levels.

        Returns:
            List of ClassificationLevel ordered by level
        """
        return db.session.query(ClassificationLevel).order_by(
            ClassificationLevel.level
        ).all()

    @classmethod
    def get_level(cls, level: int) -> ClassificationLevel | None:
        """
        Get a classification level by its value.

        Args:
            level: Level value (10, 20, 30, 40)

        Returns:
            ClassificationLevel or None
        """
        return db.session.get(ClassificationLevel, level)

    @classmethod
    def get_level_by_name(cls, name: str) -> ClassificationLevel | None:
        """
        Get a classification level by name.

        Args:
            name: Level name (e.g., '机密', '秘密', '内部', '非密')

        Returns:
            ClassificationLevel or None
        """
        return db.session.query(ClassificationLevel).filter(
            ClassificationLevel.name == name
        ).first()

    @classmethod
    def initialize_default_levels(cls) -> list[ClassificationLevel]:
        """
        Initialize default classification levels if they don't exist.

        Returns:
            List of created or existing ClassificationLevel
        """
        levels = [
            {
                "level": cls.LEVEL_CONFIDENTIAL,
                "name": "机密",
                "description": "Confidential - Highest security classification",
                "color": "#dc2626"
            },
            {
                "level": cls.LEVEL_SECRET,
                "name": "秘密",
                "description": "Secret - High security classification",
                "color": "#f59e0b"
            },
            {
                "level": cls.LEVEL_INTERNAL,
                "name": "内部",
                "description": "Internal - Medium security classification",
                "color": "#3b82f6"
            },
            {
                "level": cls.LEVEL_UNCLASSIFIED,
                "name": "非密",
                "description": "Unclassified - Lowest security classification",
                "color": "#10b981"
            },
        ]

        result = []
        for level_data in levels:
            existing = cls.get_level(level_data["level"])
            if existing:
                result.append(existing)
            else:
                level = ClassificationLevel(**level_data)
                db.session.add(level)
                result.append(level)
                logger.info(f"Created classification level {level_data['name']}")

        db.session.commit()
        return result

    @classmethod
    def can_access(cls, account_level: int, resource_level: int) -> bool:
        """
        Check if an account with a classification level can access a resource.

        Higher level numbers mean lower security (more permissive).
        Level 10 (机密) is most restrictive.
        Level 40 (非密) is least restrictive.

        Args:
            account_level: Account's classification level
            resource_level: Resource's classification level

        Returns:
            True if account can access resource
        """
        # Account can access if their level is >= resource level
        # (higher number = lower security = can access lower security resources)
        return account_level >= resource_level

    @classmethod
    def get_level_description(cls, level: int) -> str | None:
        """
        Get description for a classification level.

        Args:
            level: Level value

        Returns:
            Description string or None
        """
        classification = cls.get_level(level)
        return classification.description if classification else None

    @classmethod
    def validate_level(cls, level: int) -> bool:
        """
        Validate that a classification level exists.

        Args:
            level: Level value

        Returns:
            True if level exists
        """
        return cls.get_level(level) is not None

    @classmethod
    def get_min_level_for_resource(cls, required_level: int) -> int:
        """
        Get the minimum classification level required to access a resource.

        Args:
            required_level: Resource's required level

        Returns:
            Minimum account level needed (same as required_level)
        """
        return required_level
