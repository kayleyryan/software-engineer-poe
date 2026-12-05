"""
DeviceHub - IT Asset & Device Loan Management System.

Application factory. Creates and configures the Flask application,
registers the database helpers and the REST API / web blueprints.

Usage:
    flask --app devicehub init-db      # create schema + seed test data
    flask --app devicehub run          # start development server
"""
import os
from flask import Flask


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory (see Flask docs: 'Application Factories')."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("DEVICEHUB_SECRET", "dev-only-change-me"),
        DATABASE=os.path.join(app.instance_path, "devicehub.sqlite"),
        JSON_SORT_KEYS=False,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    from . import db, api, web
    db.init_app(app)
    app.register_blueprint(api.bp)
    app.register_blueprint(web.bp)
    return app
