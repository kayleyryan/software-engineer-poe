"""
SiteCheck - Network Site Fault Logging & Maintenance Scheduling System.

A small REST service that lets a (simulated) network operations team log
site faults, assign them to field technicians, track each ticket through
its life-cycle and report on Service Level Agreement (SLA) performance.

Usage:
    flask --app sitecheck init-db
    flask --app sitecheck run
"""
import os
from flask import Flask


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SITECHECK_SECRET", "dev-only-change-me"),
        DATABASE=os.path.join(app.instance_path, "sitecheck.sqlite"),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    from . import db, api
    db.init_app(app)
    app.register_blueprint(api.bp)

    @app.get("/")
    def home():
        """Landing page listing the API endpoints (used for the live demo link)."""
        from .repository import list_tickets, sla_report
        from flask import render_template
        return render_template("home.html", tickets=list_tickets(), sla=sla_report())

    return app
