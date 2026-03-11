"""
Classification level management API controllers.
"""
from flask_restx import Resource, fields, marshal_with
from flask_restx._http import HTTPStatus

from controllers.console import console_ns
from controllers.console.wraps import account_initialization_required, setup_required
from libs.login import login_required
from extensions.enterprise.services.classification_service import ClassificationService
from extensions.enterprise.models import ClassificationLevel


classification_fields = {
    "level": fields.Integer,
    "name": fields.String,
    "description": fields.String,
    "color": fields.String,
}

classification_model = console_ns.model("ClassificationLevel", classification_fields)

classification_list_fields = {
    "data": fields.List(fields.Nested(classification_model), attribute="items")
}

classification_list_model = console_ns.model("ClassificationLevelList", classification_list_fields)


class ClassificationListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_classification_levels")
    @console_ns.doc(description="List all classification levels")
    @console_ns.response(200, "Success", classification_list_model)
    def get(self):
        """List all classification levels."""
        levels = ClassificationService.get_all_levels()
        return {"items": levels}


class ClassificationResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_classification_level")
    @console_ns.doc(description="Get classification level by value")
    @console_ns.doc(params={"level": "Classification level value (10, 20, 30, 40)"})
    @console_ns.response(200, "Success", classification_model)
    @console_ns.response(404, "Classification level not found")
    def get(self, level: int):
        """Get classification level by value."""
        classification = ClassificationService.get_level(level)
        if not classification:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=f"Classification level {level} not found")
        return classification


class ClassificationInitResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("initialize_classification_levels")
    @console_ns.doc(description="Initialize default classification levels")
    @console_ns.response(200, "Success", classification_list_model)
    def post(self):
        """Initialize default classification levels."""
        levels = ClassificationService.initialize_default_levels()
        return {"items": levels}


# Register routes with console_ns
console_ns.add_resource(ClassificationListResource, "/classifications")
console_ns.add_resource(ClassificationResource, "/classifications/<int:level>")
console_ns.add_resource(ClassificationInitResource, "/classifications/initialize")
