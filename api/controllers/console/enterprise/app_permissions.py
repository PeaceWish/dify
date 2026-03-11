"""
App permission management API controllers.
"""
from flask_restx import Resource, fields, marshal_with
from flask_restx._http import HTTPStatus

from controllers.console import console_ns
from controllers.console.wraps import account_initialization_required, setup_required
from libs.login import login_required, current_account_with_tenant
from extensions.enterprise.services.app_permission_service import AppPermissionService
from libs.login import current_user


app_extension_fields = {
    "id": fields.String,
    "app_id": fields.String,
    "scope": fields.String,
    "classification_level": fields.Integer,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

app_extension_model = console_ns.model("AppExtension", app_extension_fields)

app_extension_list_fields = {
    "data": fields.List(fields.Nested(app_extension_model), attribute="items")
}

app_extension_list_model = console_ns.model("AppExtensionList", app_extension_list_fields)

permission_fields = {
    "id": fields.String,
    "enterprise_app_id": fields.String,
    "account_id": fields.String,
    "department_id": fields.String,
    "granted_by": fields.String,
    "created_at": fields.DateTime,
}

permission_model = console_ns.model("AppPermission", permission_fields)

permission_list_fields = {
    "data": fields.List(fields.Nested(permission_model), attribute="items")
}

permission_list_model = console_ns.model("AppPermissionList", permission_list_fields)


class AppExtensionListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_app_extensions")
    @console_ns.doc(description="Get all app extensions for current tenant")
    @console_ns.response(200, "Success", app_extension_list_model)
    def get(self):
        """Get all app extensions for current tenant."""
        _, current_tenant_id = current_account_with_tenant()
        extensions = AppPermissionService.get_app_extensions(current_tenant_id)
        return {"items": extensions}


class AppExtensionResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_app_extension")
    @console_ns.doc(description="Get app extension by app ID")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success", app_extension_model)
    @console_ns.response(404, "App extension not found")
    def get(self, app_id: str):
        """Get app extension by app ID."""
        extension = AppPermissionService.get_app_extension(app_id)
        if not extension:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=f"App extension for {app_id} not found")
        return extension

    @console_ns.doc("update_app_extension")
    @console_ns.doc(description="Update app extension")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success", app_extension_model)
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "App extension not found")
    def put(self, app_id: str):
        """Update app extension."""
        from flask import request, abort

        data = request.get_json() or {}

        try:
            extension = AppPermissionService.update_app_extension(
                app_id=app_id,
                scope=data.get("scope"),
                classification_level=data.get("classification_level")
            )
            return extension
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))

    @console_ns.doc("delete_app_extension")
    @console_ns.doc(description="Delete app extension")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success")
    @console_ns.response(404, "App extension not found")
    def delete(self, app_id: str):
        """Delete app extension."""
        try:
            AppPermissionService.delete_app_extension(app_id)
            return {"result": "success"}
        except ValueError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))


class AppExtensionCreateResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("create_app_extension")
    @console_ns.doc(description="Create a new app extension")
    @console_ns.response(201, "App extension created", app_extension_model)
    @console_ns.response(400, "Bad request")
    def post(self):
        """Create a new app extension."""
        from flask import request, abort

        data = request.get_json()
        if not data or not data.get("app_id"):
            abort(HTTPStatus.BAD_REQUEST, description="app_id is required")

        try:
            extension = AppPermissionService.create_app_extension(
                app_id=data["app_id"],
                scope=data.get("scope", "department"),
                classification_level=data.get("classification_level", 30)
            )
            return extension, 201
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


class AppPermissionListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_app_permissions")
    @console_ns.doc(description="Get all permissions for an app")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success", permission_list_model)
    @console_ns.response(404, "App extension not found")
    def get(self, app_id: str):
        """Get all permissions for an app."""
        try:
            permissions = AppPermissionService.get_app_permissions(app_id)
            return {"items": permissions}
        except ValueError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))


class AppPermissionGrantResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("grant_app_permission")
    @console_ns.doc(description="Grant app permission to account or department")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success", permission_model)
    @console_ns.response(400, "Bad request")
    def post(self, app_id: str):
        """Grant app permission to account or department."""
        from flask import request, abort

        data = request.get_json() or {}
        account_id = data.get("account_id")
        department_id = data.get("department_id")

        if not account_id and not department_id:
            abort(HTTPStatus.BAD_REQUEST, description="Either account_id or department_id is required")

        if account_id and department_id:
            abort(HTTPStatus.BAD_REQUEST, description="Cannot specify both account_id and department_id")

        user = current_user._get_current_object()

        try:
            if account_id:
                permission = AppPermissionService.grant_permission_to_account(
                    app_id=app_id,
                    account_id=account_id,
                    granted_by=user.id
                )
            else:
                permission = AppPermissionService.grant_permission_to_department(
                    app_id=app_id,
                    department_id=department_id,
                    granted_by=user.id
                )
            return permission
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


class AppPermissionRevokeResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("revoke_app_permission")
    @console_ns.doc(description="Revoke app permission from account or department")
    @console_ns.doc(params={"app_id": "Dify App ID"})
    @console_ns.response(200, "Success")
    @console_ns.response(400, "Bad request")
    def delete(self, app_id: str):
        """Revoke app permission from account or department."""
        from flask import request, abort

        data = request.get_json() or {}
        account_id = data.get("account_id")
        department_id = data.get("department_id")

        if not account_id and not department_id:
            abort(HTTPStatus.BAD_REQUEST, description="Either account_id or department_id is required")

        if account_id and department_id:
            abort(HTTPStatus.BAD_REQUEST, description="Cannot specify both account_id and department_id")

        try:
            if account_id:
                AppPermissionService.revoke_permission_from_account(app_id, account_id)
            else:
                AppPermissionService.revoke_permission_from_department(app_id, department_id)
            return {"result": "success"}
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


class AccountAppPermissionsResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_account_app_permissions")
    @console_ns.doc(description="Get all app permissions for current user")
    @console_ns.response(200, "Success")
    def get(self):
        """Get all app permissions for current user."""
        user = current_user._get_current_object()
        permissions = AppPermissionService.get_account_permissions(user.id)
        return {"items": permissions}


# Register routes with console_ns
console_ns.add_resource(AppExtensionListResource, "/apps/extensions")
console_ns.add_resource(AppExtensionCreateResource, "/apps/extensions")
console_ns.add_resource(AppExtensionResource, "/apps/extensions/<string:app_id>")
console_ns.add_resource(AppPermissionListResource, "/apps/<string:app_id>/permissions")
console_ns.add_resource(AppPermissionGrantResource, "/apps/<string:app_id>/permissions/grant")
console_ns.add_resource(AppPermissionRevokeResource, "/apps/<string:app_id>/permissions/revoke")
console_ns.add_resource(AccountAppPermissionsResource, "/apps/permissions/my")
