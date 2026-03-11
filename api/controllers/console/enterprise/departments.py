"""
Department management API controllers.
"""
from flask_restx import Resource, fields, marshal_with
from flask_restx._http import HTTPStatus

from controllers.console import console_ns
from controllers.console.wraps import account_initialization_required, setup_required
from libs.login import login_required
from extensions.enterprise.services.department_service import DepartmentService
from extensions.enterprise.errors.exceptions import (
    DepartmentNotFoundError,
    InvalidDepartmentMoveError
)
from libs.login import current_account_with_tenant
from extensions.ext_database import db
from extensions.enterprise.models import EnterpriseDepartment
from sqlalchemy import select


department_fields = {
    "id": fields.String,
    "tenant_id": fields.String,
    "parent_id": fields.String,
    "name": fields.String,
    "path": fields.String,
    "level": fields.Integer,
    "sort_order": fields.Integer,
    "external_id": fields.String,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

department_model = console_ns.model("Department", department_fields)

department_list_fields = {
    "data": fields.List(fields.Nested(department_model), attribute="items")
}

department_list_model = console_ns.model("DepartmentList", department_list_fields)


class DepartmentListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_departments")
    @console_ns.doc(description="List all departments (flat list)")
    @console_ns.response(200, "Success", department_list_model)
    def get(self):
        """List all departments (flat list)."""
        _, current_tenant_id = current_account_with_tenant()

        departments = db.session.scalars(
            select(EnterpriseDepartment).where(
                EnterpriseDepartment.tenant_id == current_tenant_id
            ).order_by(EnterpriseDepartment.sort_order)
        ).all()

        return {"items": departments}

    @console_ns.doc("create_department")
    @console_ns.doc(description="Create a new department")
    @console_ns.response(201, "Department created", department_model)
    @console_ns.response(400, "Bad request")
    @console_ns.response(404, "Parent department not found")
    def post(self):
        """Create a new department."""
        from flask import request, abort

        # Get current tenant
        _, current_tenant_id = current_account_with_tenant()

        # Validate request
        data = request.get_json()
        if not data or not data.get("name"):
            abort(HTTPStatus.BAD_REQUEST, description="Department name is required")

        name = data["name"]
        parent_id = data.get("parent_id")
        external_id = data.get("external_id")
        sort_order = data.get("sort_order", 0)

        # Create department
        try:
            department = DepartmentService.create_department(
                tenant_id=current_tenant_id,
                name=name,
                parent_id=parent_id,
                external_id=external_id,
                sort_order=sort_order
            )
            return department, 201
        except DepartmentNotFoundError as e:
            abort(HTTPStatus.NOT_FOUND, description=str(e))


class DepartmentTreeResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_department_tree")
    @console_ns.doc(description="Get complete department tree")
    @console_ns.response(200, "Success", department_list_model)
    def get(self):
        """Get complete department tree."""
        _, current_tenant_id = current_account_with_tenant()

        tree = DepartmentService.get_department_tree(current_tenant_id)
        return {"items": tree}


class DepartmentResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_department")
    @console_ns.doc(description="Get department by ID")
    @console_ns.doc(params={"department_id": "Department ID"})
    @console_ns.response(200, "Success", department_model)
    @console_ns.response(404, "Department not found")
    def get(self, department_id):
        """Get department by ID."""
        try:
            department = DepartmentService.get_department(department_id)
            return department
        except DepartmentNotFoundError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))

    @console_ns.doc("update_department")
    @console_ns.doc(description="Update a department")
    @console_ns.doc(params={"department_id": "Department ID"})
    @console_ns.response(200, "Success", department_model)
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "Department not found")
    def put(self, department_id):
        """Update a department."""
        from flask import request

        data = request.get_json() or {}

        try:
            department = DepartmentService.update_department(
                department_id=department_id,
                name=data.get("name"),
                parent_id=data.get("parent_id"),
                sort_order=data.get("sort_order")
            )
            return department
        except DepartmentNotFoundError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))
        except InvalidDepartmentMoveError as e:
            from flask import abort
            abort(HTTPStatus.BAD_REQUEST, description=str(e))

    @console_ns.doc("delete_department")
    @console_ns.doc(description="Delete a department")
    @console_ns.doc(params={"department_id": "Department ID"})
    @console_ns.response(200, "Success")
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "Department not found")
    def delete(self, department_id):
        """Delete a department."""
        try:
            DepartmentService.delete_department(department_id)
            return {"result": "success"}
        except DepartmentNotFoundError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))
        except InvalidDepartmentMoveError as e:
            from flask import abort
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


# Register routes with console_ns
console_ns.add_resource(DepartmentListResource, "/departments")
console_ns.add_resource(DepartmentTreeResource, "/departments/tree")
console_ns.add_resource(DepartmentResource, "/departments/<string:department_id>")
