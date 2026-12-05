"""Server-rendered web pages (dashboard) for DeviceHub."""
from flask import Blueprint, render_template, request

from . import services

bp = Blueprint("web", __name__)


@bp.get("/")
def dashboard():
    status = request.args.get("status") or None
    return render_template(
        "dashboard.html",
        assets=services.list_assets(status=status),
        overdue=services.overdue_loans(),
        departments=services.loans_per_department(),
        status=status,
    )
