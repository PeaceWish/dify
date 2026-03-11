"""
Enterprise account management API controllers.
"""
from flask_restx import Resource, fields, marshal_with
from flask_restx._http import HTTPStatus

from controllers.console import console_ns
from controllers.console.wraps import account_initialization_required, setup_required
from libs.login import login_required, current_account_with_tenant
from extensions.enterprise.services.account_service import AccountService
from extensions.enterprise.errors.exceptions import DepartmentNotFoundError
from libs.login import current_user


account_fields = {
    "id": fields.String,
    "account_id": fields.String,
    "username": fields.String,
    "department_id": fields.String,
    "classification_level": fields.Integer,
    "status": fields.String,
    "external_id": fields.String,
    "synced_at": fields.DateTime,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

account_model = console_ns.model("EnterpriseAccount", account_fields)

account_details_fields = {
    "id": fields.String,
    "account_id": fields.String,
    "username": fields.String,
    "department_id": fields.String,
    "department": fields.Nested(
        fields.Raw({
            "id": fields.String,
            "name": fields.String,
            "path": fields.String,
            "level": fields.Integer,
        }),
        allow_null=True
    ),
    "classification_level": fields.Integer,
    "classification": fields.Nested(
        fields.Raw({
            "level": fields.Integer,
            "name": fields.String,
            "description": fields.String,
        }),
        allow_null=True
    ),
    "status": fields.String,
    "external_id": fields.String,
    "synced_at": fields.DateTime,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

account_details_model = console_ns.model("EnterpriseAccountDetails", account_details_fields)

account_list_fields = {
    "data": fields.List(fields.Nested(account_model), attribute="items")
}

account_list_model = console_ns.model("EnterpriseAccountList", account_list_fields)


class AccountListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_accounts_by_department")
    @console_ns.doc(description="Get accounts by department ID")
    @console_ns.doc(params={"department_id": "Department ID"})
    @console_ns.response(200, "Success", account_list_model)
    def get(self, department_id: str):
        """Get accounts by department ID."""
        accounts = AccountService.get_accounts_by_department(department_id)
        return {"items": accounts}


class CurrentAccountResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_current_account_details")
    @console_ns.doc(description="Get current user's enterprise account details")
    @console_ns.response(200, "Success", account_details_model)
    @console_ns.response(404, "Enterprise account not found")
    def get(self):
        """Get current user's enterprise account details."""
        from flask import abort

        user = current_user._get_current_object()
        account_details = AccountService.get_account_with_details(user.id)

        if not account_details:
            abort(HTTPStatus.NOT_FOUND, description="Enterprise account not found")

        return account_details


class AccountDepartmentResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("assign_account_department")
    @console_ns.doc(description="Assign an account to a department")
    @console_ns.doc(params={"account_id": "Account ID"})
    @console_ns.response(200, "Success", account_model)
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "Department not found")
    def put(self, account_id: str):
        """Assign an account to a department."""
        from flask import request, abort

        data = request.get_json() or {}
        department_id = data.get("department_id")

        if not department_id:
            abort(HTTPStatus.BAD_REQUEST, description="department_id is required")

        try:
            account = AccountService.assign_department(account_id, department_id)
            return account
        except DepartmentNotFoundError as e:
            abort(HTTPStatus.NOT_FOUND, description=str(e))

    @console_ns.doc("remove_account_department")
    @console_ns.doc(description="Remove department assignment from an account")
    @console_ns.doc(params={"account_id": "Account ID"})
    @console_ns.response(200, "Success", account_model)
    def delete(self, account_id: str):
        """Remove department assignment from an account."""
        account = AccountService.remove_department(account_id)
        return account


class AccountClassificationResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("set_account_classification")
    @console_ns.doc(description="Set classification level for an account")
    @console_ns.doc(params={"account_id": "Account ID"})
    @console_ns.response(200, "Success", account_model)
    @console_ns.response(400, "Invalid operation")
    def put(self, account_id: str):
        """Set classification level for an account."""
        from flask import request, abort

        data = request.get_json() or {}
        classification_level = data.get("classification_level")

        if classification_level is None:
            abort(HTTPStatus.BAD_REQUEST, description="classification_level is required")

        try:
            account = AccountService.set_classification_level(account_id, classification_level)
            return account
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


class AccountStatusResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("enable_account")
    @console_ns.doc(description="Enable an enterprise account")
    @console_ns.doc(params={"account_id": "Account ID"})
    @console_ns.response(200, "Success", account_model)
    def post(self, account_id: str):
        """Enable an enterprise account."""
        account = AccountService.enable_account(account_id)
        return account

    @console_ns.doc("disable_account")
    @console_ns.doc(description="Disable an enterprise account")
    @console_ns.doc(params={"account_id": "Account ID"})
    @console_ns.response(200, "Success", account_model)
    def delete(self, account_id: str):
        """Disable an enterprise account."""
        account = AccountService.disable_account(account_id)
        return account


# Register routes with console_ns
console_ns.add_resource(AccountListResource, "/accounts/<string:department_id>")
console_ns.add_resource(CurrentAccountResource, "/accounts/current")
console_ns.add_resource(AccountDepartmentResource, "/accounts/<string:account_id>/department")
console_ns.add_resource(AccountClassificationResource, "/accounts/<string:account_id>/classification")
console_ns.add_resource(AccountStatusResource, "/accounts/<string:account_id>/status")
