"""
Database access layer for SiteCheck.

Uses the Python standard-library ``sqlite3`` driver. One connection is
opened per request and stored on Flask's ``g`` object; it is closed
automatically when the application context ends.

All SQL in the application uses *parameterised queries* (``?``
placeholders) to prevent SQL-injection attacks.
"""
import sqlite3
from pathlib import Path

import click
from flask import current_app, g

DB_DIR = Path(__file__).resolve().parent.parent / "database"


def get_db() -> sqlite3.Connection:
    """Return the request-scoped DB connection, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )
        g.db.row_factory = sqlite3.Row          # rows behave like dicts
        g.db.execute("PRAGMA foreign_keys = ON")  # enforce referential integrity
    return g.db


def close_db(_exc=None) -> None:
    """Close the connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed: bool = True) -> None:
    """Create all tables (schema.sql) and optionally load seed_data.sql."""
    db = get_db()
    db.executescript((DB_DIR / "schema.sql").read_text(encoding="utf-8"))
    if seed:
        db.executescript((DB_DIR / "seed_data.sql").read_text(encoding="utf-8"))
    db.commit()


@click.command("init-db")
@click.option("--no-seed", is_flag=True, help="Create empty tables only.")
def init_db_command(no_seed: bool) -> None:
    """CLI: flask --app sitecheck init-db"""
    init_db(seed=not no_seed)
    click.echo("SiteCheck database initialised.")


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
