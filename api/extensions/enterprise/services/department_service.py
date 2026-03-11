"""
Department service for managing enterprise departments.
"""
import logging
import uuid
from typing import Any

from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseDepartment
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError, InvalidDepartmentMoveError

logger = logging.getLogger(__name__)


class DepartmentService:
    """Service for department management."""

    @classmethod
    def create_department(
        cls,
        tenant_id: str,
        name: str,
        parent_id: str | None = None,
        external_id: str | None = None,
        sort_order: int = 0
    ) -> EnterpriseDepartment:
        """
        Create a new department.

        Args:
            tenant_id: Tenant ID
            name: Department name
            parent_id: Parent department ID (None for root)
            external_id: External system ID
            sort_order: Sort order

        Returns:
            Created department

        Raises:
            DepartmentNotFoundError: If parent department not found
        """
        if parent_id:
            parent = db.session.get(EnterpriseDepartment, parent_id)
            if not parent:
                raise DepartmentNotFoundError(f"Parent department {parent_id} not found")

            level = parent.level + 1
            path = f"{parent.path}{parent_id}/"
        else:
            level = 0
            path = "/"

        dept = EnterpriseDepartment(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=name,
            parent_id=parent_id,
            path=path,
            level=level,
            sort_order=sort_order,
            external_id=external_id
        )
        db.session.add(dept)
        db.session.commit()
        db.session.refresh(dept)

        return dept

    @classmethod
    def update_department(
        cls,
        department_id: str,
        name: str | None = None,
        parent_id: str | None = None,
        sort_order: int | None = None
    ) -> EnterpriseDepartment:
        """
        Update a department.

        Args:
            department_id: Department ID
            name: New name (optional)
            parent_id: New parent ID (optional)
            sort_order: New sort order (optional)

        Returns:
            Updated department

        Raises:
            DepartmentNotFoundError: If department not found
            InvalidDepartmentMoveError: If move is invalid
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        if name is not None:
            dept.name = name

        if sort_order is not None:
            dept.sort_order = sort_order

        if parent_id is not None and parent_id != dept.parent_id:
            cls._move_department(dept, parent_id)

        db.session.commit()
        db.session.refresh(dept)
        return dept

    @classmethod
    def delete_department(cls, department_id: str) -> None:
        """
        Delete a department.

        Args:
            department_id: Department ID

        Raises:
            DepartmentNotFoundError: If department not found
            InvalidDepartmentMoveError: If department has children
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")

        # Check for children
        children = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.parent_id == department_id
        ).first()

        if children:
            raise InvalidDepartmentMoveError(
                f"Cannot delete department {department_id} with children. "
                "Delete or move children first."
            )

        db.session.delete(dept)
        db.session.commit()

    @classmethod
    def get_department(cls, department_id: str) -> EnterpriseDepartment:
        """
        Get a department by ID.

        Args:
            department_id: Department ID

        Returns:
            Department

        Raises:
            DepartmentNotFoundError: If department not found
        """
        dept = db.session.get(EnterpriseDepartment, department_id)
        if not dept:
            raise DepartmentNotFoundError(f"Department {department_id} not found")
        return dept

    @classmethod
    def get_department_tree(cls, tenant_id: str) -> list[dict[str, Any]]:
        """
        Get department tree for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of root departments with nested children
        """
        # Get all departments for tenant, ordered by path
        departments = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.tenant_id == tenant_id
        ).order_by(EnterpriseDepartment.path).all()

        # Build tree structure
        dept_map = {dept.id: dept.to_dict(include_children=True) for dept in departments}

        # Build tree by adding children to parents
        tree = []
        for dept_id, dept_dict in dept_map.items():
            dept_obj = next(d for d in departments if d.id == dept_id)
            if dept_obj.parent_id and dept_obj.parent_id in dept_map:
                dept_map[dept_obj.parent_id]["children"].append(dept_dict)
            else:
                tree.append(dept_dict)

        return tree

    @classmethod
    def get_departments_by_tenant(cls, tenant_id: str) -> list[EnterpriseDepartment]:
        """
        Get all departments for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of departments ordered by path
        """
        return db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.tenant_id == tenant_id
        ).order_by(EnterpriseDepartment.path).all()

    @classmethod
    def is_in_department_or_subtree(
        cls,
        department_id: str,
        target_department_id: str
    ) -> bool:
        """
        Check if a department is in another department's subtree.

        Args:
            department_id: Department to check
            target_department_id: Target department

        Returns:
            True if department_id is in target_department_id's subtree
        """
        if department_id == target_department_id:
            return True

        dept = db.session.get(EnterpriseDepartment, department_id)
        target = db.session.get(EnterpriseDepartment, target_department_id)

        if not dept or not target:
            return False

        # Use materialized path for efficient subtree check
        return dept.path.startswith(target.path)

    @classmethod
    def _move_department(cls, dept: EnterpriseDepartment, new_parent_id: str) -> None:
        """
        Move a department to a new parent.

        Updates the department's path and level, and recursively updates
        all descendants.

        Args:
            dept: Department to move
            new_parent_id: New parent department ID

        Raises:
            InvalidDepartmentMoveError: If move would create a cycle
        """
        # Check for circular reference
        if dept.id == new_parent_id:
            raise InvalidDepartmentMoveError("Cannot move department to itself")

        new_parent = db.session.get(EnterpriseDepartment, new_parent_id)
        if not new_parent:
            raise DepartmentNotFoundError(f"Parent department {new_parent_id} not found")

        # Check if new_parent is a descendant of dept (would create cycle)
        if new_parent.path.startswith(dept.path):
            raise InvalidDepartmentMoveError(
                f"Cannot move department to its own descendant"
            )

        # Calculate new path and level
        old_path = dept.path
        new_path = f"{new_parent.path}{new_parent_id}/"
        level_diff = new_parent.level + 1 - dept.level

        # Update this department
        dept.parent_id = new_parent_id
        dept.path = new_path
        dept.level = new_parent.level + 1

        # Update all descendants' paths and levels
        descendants = db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.path.like(f"{old_path}%")
        ).all()

        for descendant in descendants:
            if descendant.id != dept.id:
                # Replace old path prefix with new path
                descendant.path = descendant.path.replace(old_path, new_path, 1)
                descendant.level += level_diff

    @classmethod
    def get_root_departments(cls, tenant_id: str) -> list[EnterpriseDepartment]:
        """
        Get all root departments (no parent) for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of root departments
        """
        return db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.tenant_id == tenant_id,
            EnterpriseDepartment.parent_id.is_(None)
        ).order_by(EnterpriseDepartment.sort_order).all()

    @classmethod
    def get_department_children(cls, department_id: str) -> list[EnterpriseDepartment]:
        """
        Get direct children of a department.

        Args:
            department_id: Department ID

        Returns:
            List of child departments
        """
        return db.session.query(EnterpriseDepartment).filter(
            EnterpriseDepartment.parent_id == department_id
        ).order_by(EnterpriseDepartment.sort_order).all()
