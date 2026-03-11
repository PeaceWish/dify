"""
Tests for EnterpriseDepartment model.
"""
import pytest
from extensions.enterprise.models.enterprise_department import EnterpriseDepartment


class TestEnterpriseDepartment:
    """Test EnterpriseDepartment model."""

    def test_create_root_department(self, db_session):
        """Test creating a root department."""
        # Arrange & Act
        dept = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(dept)
        db_session.commit()
        db_session.refresh(dept)

        # Assert
        assert dept.id is not None
        assert dept.name == "总公司"
        assert dept.parent_id is None
        assert dept.path == "/"
        assert dept.level == 0

    def test_create_child_department(self, db_session):
        """Test creating a child department."""
        # Arrange
        parent = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(parent)
        db_session.flush()

        # Act
        child = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="研发部",
            parent_id=parent.id,
            path=f"/{parent.id}/",
            level=1,
            sort_order=0
        )
        db_session.add(child)
        db_session.commit()
        db_session.refresh(child)

        # Assert
        assert child.parent_id == parent.id
        assert child.path == f"/{parent.id}/"
        assert child.level == 1
