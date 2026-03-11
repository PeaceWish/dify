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

    def test_get_subtree_departments(self, db_session):
        """Test getting all departments in subtree."""
        # Arrange
        root = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="总公司",
            parent_id=None,
            path="/",
            level=0,
            sort_order=0
        )
        db_session.add(root)
        db_session.flush()

        child1 = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="研发部",
            parent_id=root.id,
            path=f"/{root.id}/",
            level=1,
            sort_order=0
        )
        db_session.add(child1)
        db_session.flush()

        child2 = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="市场部",
            parent_id=root.id,
            path=f"/{root.id}/",
            level=1,
            sort_order=1
        )
        db_session.add(child2)
        db_session.flush()

        grandchild = EnterpriseDepartment(
            tenant_id="test-tenant-id",
            name="前端组",
            parent_id=child1.id,
            path=f"/{root.id}/{child1.id}/",
            level=2,
            sort_order=0
        )
        db_session.add(grandchild)
        db_session.commit()

        # Act
        from sqlalchemy import or_
        subtree = db_session.query(EnterpriseDepartment).filter(
            or_(
                EnterpriseDepartment.id == root.id,
                EnterpriseDepartment.path.like(f"{root.path}%")
            )
        ).order_by(EnterpriseDepartment.level).all()

        # Assert
        assert len(subtree) == 4
        assert subtree[0].name == "总公司"
        assert subtree[1].name in ["研发部", "市场部"]
        assert subtree[3].name == "前端组"
