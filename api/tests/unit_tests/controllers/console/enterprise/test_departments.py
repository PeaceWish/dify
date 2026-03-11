"""
Department controller tests.
"""
import pytest
from unittest.mock import MagicMock, patch

from controllers.console.enterprise.departments import (
    DepartmentListResource,
    DepartmentTreeResource,
    DepartmentResource,
)


class TestDepartmentListResource:
    """Tests for DepartmentListResource."""

    @patch("controllers.console.enterprise.departments.current_account_with_tenant")
    @patch("controllers.console.enterprise.departments.db")
    def test_get_departments_returns_flat_list(
        self, mock_db, mock_current_account
    ):
        """Test GET /departments returns flat list of departments."""
        # Arrange
        _, current_tenant_id = mock_current_account.return_value = (
            MagicMock(),
            "tenant-123",
        )

        mock_dept1 = MagicMock()
        mock_dept1.id = "dept-1"
        mock_dept1.name = "Engineering"
        mock_dept1.parent_id = None

        mock_dept2 = MagicMock()
        mock_dept2.id = "dept-2"
        mock_dept2.name = "Sales"
        mock_dept2.parent_id = None

        mock_db.session.scalars.return_value.all.return_value = [
            mock_dept1,
            mock_dept2,
        ]

        resource = DepartmentListResource()

        # Act
        result = resource.get()

        # Assert
        assert result == {"items": [mock_dept1, mock_dept2]}
        mock_db.session.scalars.assert_called_once()

    @patch("controllers.console.enterprise.departments.current_account_with_tenant")
    @patch("controllers.console.enterprise.departments.DepartmentService")
    def test_post_department_creates_new_department(
        self, mock_service, mock_current_account
    ):
        """Test POST /departments creates new department."""
        # Arrange
        _, current_tenant_id = mock_current_account.return_value = (
            MagicMock(),
            "tenant-123",
        )

        mock_request = MagicMock()
        mock_request.get_json.return_value = {
            "name": "Marketing",
            "parent_id": None,
            "sort_order": 0,
        }

        mock_dept = MagicMock()
        mock_dept.id = "new-dept-id"
        mock_dept.name = "Marketing"

        mock_service.create_department.return_value = mock_dept

        resource = DepartmentListResource()

        # Act
        with patch("flask.request", mock_request):
            result, status_code = resource.post()

        # Assert
        assert status_code == 201
        assert result == mock_dept
        mock_service.create_department.assert_called_once_with(
            tenant_id="tenant-123",
            name="Marketing",
            parent_id=None,
            external_id=None,
            sort_order=0,
        )

    def test_post_department_returns_400_when_name_missing(self):
        """Test POST /departments returns 400 when name is missing."""
        # Arrange
        from flask_restx._http import HTTPStatus

        mock_request = MagicMock()
        mock_request.get_json.return_value = {}

        mock_current = MagicMock()
        mock_current.return_value = (MagicMock(), "tenant-123")

        resource = DepartmentListResource()

        # Act & Assert
        with patch("controllers.console.enterprise.departments.current_account_with_tenant", mock_current):
            with patch("flask.request", mock_request):
                with patch("flask.abort") as mock_abort:
                    mock_abort.side_effect = SystemExit
                    with pytest.raises(SystemExit):
                        resource.post()
                    mock_abort.assert_called_once_with(HTTPStatus.BAD_REQUEST, description="Department name is required")


class TestDepartmentTreeResource:
    """Tests for DepartmentTreeResource."""

    @patch("controllers.console.enterprise.departments.current_account_with_tenant")
    @patch("controllers.console.enterprise.departments.DepartmentService")
    def test_get_department_tree_returns_tree_structure(
        self, mock_service, mock_current_account
    ):
        """Test GET /departments/tree returns tree structure."""
        # Arrange
        _, current_tenant_id = mock_current_account.return_value = (
            MagicMock(),
            "tenant-123",
        )

        expected_tree = [
            {
                "id": "dept-1",
                "name": "Engineering",
                "children": [
                    {"id": "dept-2", "name": "Backend", "children": []},
                ],
            }
        ]
        mock_service.get_department_tree.return_value = expected_tree

        resource = DepartmentTreeResource()

        # Act
        result = resource.get()

        # Assert
        assert result == {"items": expected_tree}
        mock_service.get_department_tree.assert_called_once_with("tenant-123")


class TestDepartmentResource:
    """Tests for DepartmentResource."""

    @patch("controllers.console.enterprise.departments.DepartmentService")
    def test_get_department_returns_department(self, mock_service):
        """Test GET /departments/<id> returns department."""
        # Arrange
        mock_dept = MagicMock()
        mock_dept.id = "dept-123"
        mock_dept.name = "Engineering"

        mock_service.get_department.return_value = mock_dept

        resource = DepartmentResource()

        # Act
        result = resource.get("dept-123")

        # Assert
        assert result == mock_dept
        mock_service.get_department.assert_called_once_with("dept-123")

    def test_get_department_returns_404_when_not_found(self):
        """Test GET /departments/<id> returns 404 when not found."""
        # Arrange
        from extensions.enterprise.errors.exceptions import DepartmentNotFoundError

        mock_service = MagicMock()
        mock_service.get_department.side_effect = DepartmentNotFoundError(
            "Department dept-123 not found"
        )

        resource = DepartmentResource()

        # Act & Assert
        with patch("controllers.console.enterprise.departments.DepartmentService", mock_service):
            with patch("flask.abort") as mock_abort:
                resource.get("dept-123")
                mock_abort.assert_called_once()

    def test_put_department_updates_department(self):
        """Test PUT /departments/<id> updates department."""
        # Arrange
        mock_request = MagicMock()
        mock_request.get_json.return_value = {
            "name": "Engineering Updated",
            "sort_order": 1,
        }

        mock_service = MagicMock()
        mock_dept = MagicMock()
        mock_dept.id = "dept-123"
        mock_dept.name = "Engineering Updated"

        mock_service.update_department.return_value = mock_dept

        resource = DepartmentResource()

        # Act
        with patch("controllers.console.enterprise.departments.DepartmentService", mock_service):
            with patch("flask.request", mock_request):
                result = resource.put("dept-123")

        # Assert
        assert result == mock_dept
        mock_service.update_department.assert_called_once_with(
            department_id="dept-123",
            name="Engineering Updated",
            parent_id=None,
            sort_order=1,
        )

    @patch("controllers.console.enterprise.departments.DepartmentService")
    def test_delete_department_deletes_department(self, mock_service):
        """Test DELETE /departments/<id> deletes department."""
        # Arrange
        mock_service.delete_department.return_value = None

        resource = DepartmentResource()

        # Act
        result = resource.delete("dept-123")

        # Assert
        assert result == {"result": "success"}
        mock_service.delete_department.assert_called_once_with("dept-123")
