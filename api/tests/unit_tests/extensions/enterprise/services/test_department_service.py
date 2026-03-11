"""
Tests for DepartmentService.
"""
import pytest
from extensions.enterprise.services.department_service import DepartmentService
from extensions.enterprise.models import EnterpriseDepartment
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError, InvalidDepartmentMoveError


class TestDepartmentService:
    """Test DepartmentService."""

    def test_create_root_department(self, db_session_with_containers):
        """Test creating a root department."""
        # Act
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        # Assert
        assert dept.id is not None
        assert dept.name == "总公司"
        assert dept.parent_id is None
        assert dept.path == "/"
        assert dept.level == 0

    def test_create_child_department(self, db_session_with_containers):
        """Test creating a child department."""
        # Arrange
        parent = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        # Act
        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=parent.id
        )

        # Assert
        assert child.parent_id == parent.id
        assert child.path == f"/{parent.id}/"
        assert child.level == 1

    def test_get_department_tree(self, db_session_with_containers):
        """Test getting department tree."""
        # Arrange
        root = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        child1 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=root.id
        )

        child2 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="市场部",
            parent_id=root.id
        )

        # Act
        tree = DepartmentService.get_department_tree("tenant-1")

        # Assert
        assert len(tree) == 1
        assert tree[0]["name"] == "总公司"
        assert len(tree[0]["children"]) == 2
        child_names = {c["name"] for c in tree[0]["children"]}
        assert child_names == {"研发部", "市场部"}

    def test_is_in_department_or_subtree(self, db_session_with_containers):
        """Test department subtree check."""
        # Arrange
        root = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="总公司"
        )

        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="研发部",
            parent_id=root.id
        )

        grandchild = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="前端组",
            parent_id=child.id
        )

        # Act & Assert
        assert DepartmentService.is_in_department_or_subtree(root.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(child.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(grandchild.id, root.id) is True
        assert DepartmentService.is_in_department_or_subtree(root.id, child.id) is False

    def test_update_department_name(self, db_session_with_containers):
        """Test updating department name."""
        # Arrange
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="旧名称"
        )

        # Act
        updated = DepartmentService.update_department(
            dept.id,
            name="新名称"
        )

        # Assert
        assert updated.name == "新名称"

    def test_delete_department(self, db_session_with_containers):
        """Test deleting a department."""
        # Arrange
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="待删除部门"
        )

        # Act
        DepartmentService.delete_department(dept.id)

        # Assert
        from extensions.ext_database import db
        deleted = db.session.get(EnterpriseDepartment, dept.id)
        assert deleted is None

    def test_move_department(self, db_session_with_containers):
        """Test moving a department to new parent."""
        # Arrange
        root1 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="根部门1"
        )
        root2 = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="根部门2"
        )
        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="子部门",
            parent_id=root1.id
        )

        # Act
        updated = DepartmentService.update_department(
            child.id,
            parent_id=root2.id
        )

        # Assert
        assert updated.parent_id == root2.id
        assert updated.path == f"/{root2.id}/"

    def test_cannot_move_to_self(self, db_session_with_containers):
        """Test that department cannot be moved to itself."""
        # Arrange
        dept = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="部门"
        )

        # Act & Assert
        with pytest.raises(InvalidDepartmentMoveError):
            DepartmentService.update_department(
                dept.id,
                parent_id=dept.id
            )

    def test_cannot_move_to_descendant(self, db_session_with_containers):
        """Test that department cannot be moved to its own descendant."""
        # Arrange
        root = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="根部门"
        )
        child = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="子部门",
            parent_id=root.id
        )
        grandchild = DepartmentService.create_department(
            tenant_id="tenant-1",
            name="孙部门",
            parent_id=child.id
        )

        # Act & Assert
        with pytest.raises(InvalidDepartmentMoveError):
            DepartmentService.update_department(
                root.id,
                parent_id=grandchild.id
            )

    def test_update_nonexistent_department_raises_error(self, db_session_with_containers):
        """Test that updating nonexistent department raises error."""
        # Act & Assert
        with pytest.raises(DepartmentNotFoundError):
            DepartmentService.update_department(
                "nonexistent-id",
                name="新名称"
            )

    def test_delete_nonexistent_department_raises_error(self, db_session_with_containers):
        """Test that deleting nonexistent department raises error."""
        # Act & Assert
        with pytest.raises(DepartmentNotFoundError):
            DepartmentService.delete_department("nonexistent-id")
