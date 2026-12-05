"""
REST API for SiteCheck.

    GET   /api/tickets?status=&region=&priority=
    POST  /api/tickets                         log a fault
    GET   /api/tickets/<id>                    detail + history
    POST  /api/tickets/<id>/assign             {"technician_id": n}
    POST  /api/tickets/<id>/status             {"status": "...", "note": "...", "root_cause": "..."}
    POST  /api/visits                          schedule maintenance visit
    GET   /api/reports/sla                     SLA compliance per region
    GET   /api/reports/workload                open tickets per technician
"""
from flask import Blueprint, jsonify, request

from . import repository as repo

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.errorhandler(repo.NotFound)
def _nf(e):
    return jsonify(error=str(e)), 404


@bp.errorhandler(repo.RuleViolation)
def _rv(e):
    return jsonify(error=str(e)), 422


def _body() -> dict:
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        raise repo.RuleViolation("Request body must be a JSON object")
    return d


@bp.get("/tickets")
def tickets():
    a = request.args
    return jsonify(repo.list_tickets(a.get("status"), a.get("region"), a.get("priority")))


@bp.post("/tickets")
def log_fault():
    d = _body()
    try:
        return jsonify(repo.log_fault(d["site_code"], int(d["category_id"]),
                                      d["priority"], d.get("description", ""))), 201
    except (KeyError, ValueError):
        raise repo.RuleViolation("site_code, category_id and priority are required")


@bp.get("/tickets/<int:tid>")
def ticket(tid):
    return jsonify(repo.get_ticket(tid))


@bp.post("/tickets/<int:tid>/assign")
def assign(tid):
    try:
        return jsonify(repo.assign(tid, int(_body()["technician_id"])))
    except (KeyError, ValueError):
        raise repo.RuleViolation("technician_id is required")


@bp.post("/tickets/<int:tid>/status")
def status(tid):
    d = _body()
    return jsonify(repo.change_status(tid, d.get("status", ""), d.get("note"),
                                      d.get("root_cause")))


@bp.post("/visits")
def visits():
    d = _body()
    try:
        return jsonify(repo.schedule_visit(int(d["site_id"]), int(d["technician_id"]),
                                           d["planned_date"], d["visit_type"])), 201
    except (KeyError, ValueError):
        raise repo.RuleViolation("site_id, technician_id, planned_date, visit_type required")


@bp.get("/reports/sla")
def sla():
    return jsonify(repo.sla_report())


@bp.get("/reports/workload")
def workload():
    return jsonify(repo.technician_workload())
