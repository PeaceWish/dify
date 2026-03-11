"""
Dataset permission management API controllers.
"""
from flask_restx import Resource, fields, marshal_with
from flask_restx._http import HTTPStatus

from controllers.console import console_ns
from controllers.console.wraps import account_initialization_required, setup_required
from libs.login import login_required, current_account_with_tenant
from extensions.enterprise.services.dataset_permission_service import DatasetPermissionService


dataset_extension_fields = {
    "id": fields.String,
    "dataset_id": fields.String,
    "classification_level": fields.Integer,
    "calculated_level": fields.Integer,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

dataset_extension_model = console_ns.model("DatasetExtension", dataset_extension_fields)

dataset_extension_list_fields = {
    "data": fields.List(fields.Nested(dataset_extension_model), attribute="items")
}

dataset_extension_list_model = console_ns.model("DatasetExtensionList", dataset_extension_list_fields)

document_extension_fields = {
    "id": fields.String,
    "document_id": fields.String,
    "classification_level": fields.Integer,
    "created_at": fields.DateTime,
    "updated_at": fields.DateTime,
}

document_extension_model = console_ns.model("DocumentExtension", document_extension_fields)


class DatasetExtensionListResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_dataset_extensions")
    @console_ns.doc(description="Get all dataset extensions for current tenant")
    @console_ns.response(200, "Success", dataset_extension_list_model)
    def get(self):
        """Get all dataset extensions for current tenant."""
        _, current_tenant_id = current_account_with_tenant()
        extensions = DatasetPermissionService.get_dataset_extensions(current_tenant_id)
        return {"items": extensions}


class DatasetExtensionResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_dataset_extension")
    @console_ns.doc(description="Get dataset extension by dataset ID")
    @console_ns.doc(params={"dataset_id": "Dify Dataset ID"})
    @console_ns.response(200, "Success", dataset_extension_model)
    @console_ns.response(404, "Dataset extension not found")
    def get(self, dataset_id: str):
        """Get dataset extension by dataset ID."""
        extension = DatasetPermissionService.get_dataset_extension(dataset_id)
        if not extension:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=f"Dataset extension for {dataset_id} not found")
        return extension

    @console_ns.doc("update_dataset_extension")
    @console_ns.doc(description="Update dataset extension")
    @console_ns.doc(params={"dataset_id": "Dify Dataset ID"})
    @console_ns.response(200, "Success", dataset_extension_model)
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "Dataset extension not found")
    def put(self, dataset_id: str):
        """Update dataset extension."""
        from flask import request, abort

        data = request.get_json() or {}

        try:
            extension = DatasetPermissionService.update_dataset_extension(
                dataset_id=dataset_id,
                classification_level=data.get("classification_level")
            )
            return extension
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))

    @console_ns.doc("delete_dataset_extension")
    @console_ns.doc(description="Delete dataset extension")
    @console_ns.doc(params={"dataset_id": "Dify Dataset ID"})
    @console_ns.response(200, "Success")
    @console_ns.response(404, "Dataset extension not found")
    def delete(self, dataset_id: str):
        """Delete dataset extension."""
        try:
            DatasetPermissionService.delete_dataset_extension(dataset_id)
            return {"result": "success"}
        except ValueError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))


class DatasetExtensionCreateResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("create_dataset_extension")
    @console_ns.doc(description="Create a new dataset extension")
    @console_ns.response(201, "Dataset extension created", dataset_extension_model)
    @console_ns.response(400, "Bad request")
    def post(self):
        """Create a new dataset extension."""
        from flask import request, abort

        data = request.get_json()
        if not data or not data.get("dataset_id"):
            abort(HTTPStatus.BAD_REQUEST, description="dataset_id is required")

        try:
            extension = DatasetPermissionService.create_dataset_extension(
                dataset_id=data["dataset_id"],
                classification_level=data.get("classification_level", 30)
            )
            return extension, 201
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


class DocumentExtensionResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("get_document_extension")
    @console_ns.doc(description="Get document extension by document ID")
    @console_ns.doc(params={"document_id": "Dify Document ID"})
    @console_ns.response(200, "Success", document_extension_model)
    @console_ns.response(404, "Document extension not found")
    def get(self, document_id: str):
        """Get document extension by document ID."""
        extension = DatasetPermissionService.get_document_extension(document_id)
        if not extension:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=f"Document extension for {document_id} not found")
        return extension

    @console_ns.doc("update_document_extension")
    @console_ns.doc(description="Update document extension")
    @console_ns.doc(params={"document_id": "Dify Document ID"})
    @console_ns.response(200, "Success", document_extension_model)
    @console_ns.response(400, "Invalid operation")
    @console_ns.response(404, "Document extension not found")
    def put(self, document_id: str):
        """Update document extension."""
        from flask import request, abort

        data = request.get_json() or {}

        if data.get("classification_level") is None:
            abort(HTTPStatus.BAD_REQUEST, description="classification_level is required")

        try:
            extension = DatasetPermissionService.update_document_extension(
                document_id=document_id,
                classification_level=data["classification_level"]
            )
            return extension
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))

    @console_ns.doc("delete_document_extension")
    @console_ns.doc(description="Delete document extension")
    @console_ns.doc(params={"document_id": "Dify Document ID"})
    @console_ns.response(200, "Success")
    @console_ns.response(404, "Document extension not found")
    def delete(self, document_id: str):
        """Delete document extension."""
        try:
            DatasetPermissionService.delete_document_extension(document_id)
            return {"result": "success"}
        except ValueError as e:
            from flask import abort
            abort(HTTPStatus.NOT_FOUND, description=str(e))


class DocumentExtensionCreateResource(Resource):
    method_decorators = [account_initialization_required, login_required, setup_required]

    @console_ns.doc("create_document_extension")
    @console_ns.doc(description="Create a new document extension")
    @console_ns.response(201, "Document extension created", document_extension_model)
    @console_ns.response(400, "Bad request")
    def post(self):
        """Create a new document extension."""
        from flask import request, abort

        data = request.get_json()
        if not data or not data.get("document_id"):
            abort(HTTPStatus.BAD_REQUEST, description="document_id is required")

        try:
            extension = DatasetPermissionService.create_document_extension(
                document_id=data["document_id"],
                classification_level=data.get("classification_level", 30)
            )
            return extension, 201
        except ValueError as e:
            abort(HTTPStatus.BAD_REQUEST, description=str(e))


# Register routes with console_ns
console_ns.add_resource(DatasetExtensionListResource, "/datasets/extensions")
console_ns.add_resource(DatasetExtensionCreateResource, "/datasets/extensions")
console_ns.add_resource(DatasetExtensionResource, "/datasets/extensions/<string:dataset_id>")
console_ns.add_resource(DocumentExtensionCreateResource, "/documents/extensions")
console_ns.add_resource(DocumentExtensionResource, "/documents/extensions/<string:document_id>")
