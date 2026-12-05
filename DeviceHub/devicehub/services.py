"""
Business logic (service layer) for DeviceHub.

Keeps the rules of the system in one place so that both the REST API
and the web pages use the same, tested behaviour.

Business rules implemented (see Requirements Specification DH-SRS):
    BR-01  An asset can only be issued if its status is AVAILABLE.
    BR-02  Only active employees may borrow assets.
    BR-03  An employee may hold at most MAX_OPEN_LOANS open loans.
    BR-04  The due date defaults to issue date + category.max_loan_days
           and may not exceed that limit.
    BR-05  On return, condition DAMAGED -> asset REPAIR,
           LOST -> RETIRED, GOOD -> AVAILABLE (DB trigger).
"""
from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime, timedelta

from .db import get_db

MAX_OPEN_LOANS = 3
ASSET_TAG_RE = re.compile(r"^DH-\d{6}$")
VALID_STATUSES = {"AVAILABLE", "ON_LOAN", "REPAIR", "RETIRED"}
VALID_CONDITIONS = {"GOOD", "DAMAGED", "LOST"}


class ValidationError(Exception):
    """Raised when input data breaks a validation or business rule."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


# ----------------------------------------------------------------- assets
def list_assets(status: str | None = None, category: str | None = None) -> list[dict]:
    """Return assets, optionally filtered by status and/or category name."""
    sql = (
        "SELECT a.asset_id, a.asset_tag, a.serial_number, a.make, a.model, "
        "       c.name AS category, a.status, a.purchase_date, a.purchase_cost "
        "  FROM asset a JOIN asset_category c ON c.category_id = a.category_id "
        " WHERE 1 = 1"
    )
    params: list = []
    if status:
        if status not in VALID_STATUSES:
            raise ValidationError(f"Unknown status '{status}'.")
        sql += " AND a.status = ?"
        params.append(status)
    if category:
        sql += " AND c.name = ?"
        params.append(category)
    sql += " ORDER BY a.asset_tag"
    return [dict(r) for r in get_db().execute(sql, params).fetchall()]


def get_asset(asset_id: int) -> dict:
    row = get_db().execute("SELECT * FROM asset WHERE asset_id = ?", (asset_id,)).fetchone()
    if row is None:
        raise ValidationError(f"Asset {asset_id} not found.", 404)
    return dict(row)


def create_asset(data: dict) -> dict:
    """Validate and insert a new asset. Returns the created record."""
    required = ["asset_tag", "serial_number", "make", "model", "category_id",
                "purchase_date", "purchase_cost"]
    missing = [f for f in required if data.get(f) in (None, "")]
    if missing:
        raise ValidationError("Missing required field(s): " + ", ".join(missing))
    if not ASSET_TAG_RE.match(str(data["asset_tag"])):
        raise ValidationError("asset_tag must have the format DH-999999.")
    try:
        cost = float(data["purchase_cost"])
        date.fromisoformat(str(data["purchase_date"]))
    except ValueError:
        raise ValidationError("purchase_cost must be numeric and purchase_date YYYY-MM-DD.")
    if cost < 0:
        raise ValidationError("purchase_cost cannot be negative.")
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO asset (asset_tag, serial_number, make, model, category_id, "
            "purchase_date, purchase_cost) VALUES (?,?,?,?,?,?,?)",
            (data["asset_tag"], data["serial_number"], data["make"], data["model"],
             int(data["category_id"]), data["purchase_date"], cost),
        )
        db.execute("INSERT INTO audit_log(entity, entity_id, action, detail) VALUES (?,?,?,?)",
                   ("asset", cur.lastrowid, "CREATE", data["asset_tag"]))
        db.commit()
    except sqlite3.IntegrityError as exc:
        db.rollback()
        raise ValidationError(f"Asset could not be saved: {exc}", 409)
    return get_asset(cur.lastrowid)


def update_asset_status(asset_id: int, status: str) -> dict:
    if status not in VALID_STATUSES:
        raise ValidationError(f"Unknown status '{status}'.")
    asset = get_asset(asset_id)
    if asset["status"] == "ON_LOAN" and status != "ON_LOAN":
        raise ValidationError("Asset is on loan - record a return instead.", 409)
    db = get_db()
    db.execute("UPDATE asset SET status = ? WHERE asset_id = ?", (status, asset_id))
    db.execute("INSERT INTO audit_log(entity, entity_id, action, detail) VALUES (?,?,?,?)",
               ("asset", asset_id, "STATUS", status))
    db.commit()
    return get_asset(asset_id)


def delete_asset(asset_id: int) -> None:
    """Delete an asset that has never been loaned (history is preserved)."""
    get_asset(asset_id)
    db = get_db()
    used = db.execute("SELECT COUNT(*) FROM loan WHERE asset_id = ?", (asset_id,)).fetchone()[0]
    if used:
        raise ValidationError("Asset has loan history; retire it instead of deleting.", 409)
    db.execute("DELETE FROM asset WHERE asset_id = ?", (asset_id,))
    db.commit()


# ------------------------------------------------------------------ loans
def issue_loan(asset_id: int, employee_id: int, due_date: str | None = None,
               notes: str | None = None, today: date | None = None) -> dict:
    """Issue an asset to an employee, applying BR-01 to BR-04."""
    db = get_db()
    today = today or date.today()
    asset = db.execute(
        "SELECT a.status, c.max_loan_days FROM asset a "
        "JOIN asset_category c ON c.category_id = a.category_id WHERE a.asset_id = ?",
        (asset_id,)).fetchone()
    if asset is None:
        raise ValidationError(f"Asset {asset_id} not found.", 404)
    if asset["status"] != "AVAILABLE":                                    # BR-01
        raise ValidationError(f"Asset is not available (status {asset['status']}).", 409)

    emp = db.execute("SELECT is_active FROM employee WHERE employee_id = ?",
                     (employee_id,)).fetchone()
    if emp is None:
        raise ValidationError(f"Employee {employee_id} not found.", 404)
    if not emp["is_active"]:                                              # BR-02
        raise ValidationError("Employee is inactive and may not borrow assets.", 409)

    open_loans = db.execute(
        "SELECT COUNT(*) FROM loan WHERE employee_id = ? AND returned_at IS NULL",
        (employee_id,)).fetchone()[0]
    if open_loans >= MAX_OPEN_LOANS:                                      # BR-03
        raise ValidationError(f"Employee already has {MAX_OPEN_LOANS} open loans.", 409)

    limit = today + timedelta(days=asset["max_loan_days"])               # BR-04
    if due_date:
        try:
            due = date.fromisoformat(due_date)
        except ValueError:
            raise ValidationError("due_date must be YYYY-MM-DD.")
        if due <= today or due > limit:
            raise ValidationError(f"due_date must be after today and on/before {limit}.")
    else:
        due = limit

    cur = db.execute(
        "INSERT INTO loan (asset_id, employee_id, issued_at, due_date, notes) "
        "VALUES (?,?,?,?,?)",
        (asset_id, employee_id, datetime.combine(today, datetime.now().time())
         .strftime("%Y-%m-%d %H:%M:%S"), due.isoformat(), notes))
    db.commit()
    return get_loan(cur.lastrowid)


def return_loan(loan_id: int, condition: str = "GOOD") -> dict:
    """Record the return of a loan; the DB trigger updates asset status (BR-05)."""
    if condition not in VALID_CONDITIONS:
        raise ValidationError("condition must be GOOD, DAMAGED or LOST.")
    loan = get_loan(loan_id)
    if loan["returned_at"]:
        raise ValidationError("Loan has already been returned.", 409)
    db = get_db()
    db.execute("UPDATE loan SET returned_at = datetime('now'), return_condition = ? "
               "WHERE loan_id = ?", (condition, loan_id))
    db.commit()
    return get_loan(loan_id)


def get_loan(loan_id: int) -> dict:
    row = get_db().execute("SELECT * FROM loan WHERE loan_id = ?", (loan_id,)).fetchone()
    if row is None:
        raise ValidationError(f"Loan {loan_id} not found.", 404)
    return dict(row)


def overdue_loans() -> list[dict]:
    return [dict(r) for r in get_db().execute(
        "SELECT * FROM v_overdue_loans ORDER BY days_overdue DESC").fetchall()]


def loans_per_department() -> list[dict]:
    """Report: number of open loans and value of assets on loan per department."""
    sql = """
        SELECT d.name AS department,
               COUNT(l.loan_id) AS open_loans,
               COALESCE(SUM(a.purchase_cost), 0) AS value_on_loan
          FROM department d
          LEFT JOIN employee e ON e.department_id = d.department_id
          LEFT JOIN loan l     ON l.employee_id = e.employee_id AND l.returned_at IS NULL
          LEFT JOIN asset a    ON a.asset_id = l.asset_id
         GROUP BY d.department_id
         ORDER BY open_loans DESC, d.name"""
    return [dict(r) for r in get_db().execute(sql).fetchall()]
