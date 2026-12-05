"""
REST API blueprint for DeviceHub (JSON over HTTP).

Endpoint summary (see Software Design Specification, section 6):

    GET    /api/assets?status=&category=   list assets
    POST   /api/assets                     create asset
    GET    /api/assets/<id>                asset detail
    PATCH  /api/assets/<id>/status         change status
    DELETE /api/assets/<id>                delete unused asset
    POST   /api/loans                      issue a loan
    POST   /api/loans/<id>/return          return a loan
    GET    /api/reports/overdue            overdue loans
    GET    /api/reports/departments        open loans per department
"""
from flask import Blueprint, jsonify, request

from . import services
from .services import ValidationError

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.errorhandler(ValidationError)
def handle_validation(err: ValidationError):
    return jsonify(error=str(err)), err.status


def _json() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object.")
    return data


@bp.get("/assets")
def assets_list():
    return jsonify(services.list_assets(request.args.get("status"),
                                        request.args.get("category")))


@bp.post("/assets")
def assets_create():
    return jsonify(services.create_asset(_json())), 201


@bp.get("/assets/<int:asset_id>")
def assets_detail(asset_id: int):
    return jsonify(services.get_asset(asset_id))


@bp.patch("/assets/<int:asset_id>/status")
def assets_status(asset_id: int):
    return jsonify(services.update_asset_status(asset_id, _json().get("status", "")))


@bp.delete("/assets/<int:asset_id>")
def assets_delete(asset_id: int):
    services.delete_asset(asset_id)
    return "", 204


@bp.post("/loans")
def loans_issue():
    d = _json()
    try:
        asset_id, employee_id = int(d["asset_id"]), int(d["employee_id"])
    except (KeyError, TypeError, ValueError):
        raise ValidationError("asset_id and employee_id are required integers.")
    return jsonify(services.issue_loan(asset_id, employee_id,
                                       d.get("due_date"), d.get("notes"))), 201


@bp.post("/loans/<int:loan_id>/return")
def loans_return(loan_id: int):
    d = request.get_json(silent=True) or {}
    return jsonify(services.return_loan(loan_id, d.get("condition", "GOOD")))


@bp.get("/reports/overdue")
def report_overdue():
    return jsonify(services.overdue_loans())


@bp.get("/reports/departments")
def report_departments():
    return jsonify(services.loans_per_department())
