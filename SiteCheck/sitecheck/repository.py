"""
Data-access + business logic for SiteCheck tickets, sites and visits.
All SQL uses parameterised queries.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime

from .db import get_db
from .workflow import (TS_FMT, TransitionError, check_transition, sla_due,
                       technician_can_take)


class NotFound(Exception):
    pass


class RuleViolation(Exception):
    pass


def _now(now: datetime | None) -> datetime:
    return (now or datetime.now()).replace(microsecond=0)


def _next_ref(db, year: int) -> str:
    n = db.execute("SELECT COUNT(*) FROM fault_ticket WHERE ticket_ref LIKE ?",
                   (f"FT-{year}-%",)).fetchone()[0]
    return f"FT-{year}-{n + 1:06d}"


# ------------------------------------------------------------------ queries
def list_tickets(status: str | None = None, region: str | None = None,
                 priority: str | None = None) -> list[dict]:
    sql = ("SELECT t.ticket_id, t.ticket_ref, s.site_code, r.code AS region, "
           "t.priority, c.name AS category, t.status, te.full_name AS technician, "
           "t.opened_at, t.sla_due_at, t.resolved_at "
           "FROM fault_ticket t "
           "JOIN site s ON s.site_id = t.site_id "
           "JOIN region r ON r.region_id = s.region_id "
           "JOIN fault_category c ON c.category_id = t.category_id "
           "LEFT JOIN technician te ON te.technician_id = t.technician_id WHERE 1=1")
    params: list = []
    for col, val in (("t.status", status), ("r.code", region), ("t.priority", priority)):
        if val:
            sql += f" AND {col} = ?"
            params.append(val)
    sql += " ORDER BY t.priority, t.opened_at"
    return [dict(r) for r in get_db().execute(sql, params).fetchall()]


def get_ticket(ticket_id: int) -> dict:
    row = get_db().execute("SELECT * FROM fault_ticket WHERE ticket_id = ?",
                           (ticket_id,)).fetchone()
    if row is None:
        raise NotFound(f"Ticket {ticket_id} not found")
    t = dict(row)
    t["history"] = [dict(h) for h in get_db().execute(
        "SELECT from_status, to_status, note, updated_at FROM ticket_update "
        "WHERE ticket_id = ? ORDER BY update_id", (ticket_id,)).fetchall()]
    return t


# ------------------------------------------------------------------ commands
def log_fault(site_code: str, category_id: int, priority: str, description: str,
              now: datetime | None = None) -> dict:
    """Create a new fault ticket and calculate its SLA deadline."""
    if not description or len(description.strip()) < 10:
        raise RuleViolation("description must be at least 10 characters")
    db = get_db()
    site = db.execute("SELECT site_id FROM site WHERE site_code = ?", (site_code,)).fetchone()
    if site is None:
        raise NotFound(f"Site {site_code} not found")
    pr = db.execute("SELECT sla_hours FROM priority_level WHERE priority = ?",
                    (priority,)).fetchone()
    if pr is None:
        raise RuleViolation("priority must be one of P1, P2, P3, P4")
    opened = _now(now)
    due = sla_due(opened, pr["sla_hours"])
    try:
        cur = db.execute(
            "INSERT INTO fault_ticket (ticket_ref, site_id, category_id, priority, "
            "description, opened_at, sla_due_at) VALUES (?,?,?,?,?,?,?)",
            (_next_ref(db, opened.year), site["site_id"], category_id, priority,
             description.strip(), opened.strftime(TS_FMT), due.strftime(TS_FMT)))
    except sqlite3.IntegrityError as exc:
        db.rollback()
        raise RuleViolation(str(exc))
    db.execute("INSERT INTO ticket_update (ticket_id, from_status, to_status, note, updated_at) "
               "VALUES (?,?,?,?,?)", (cur.lastrowid, None, "OPEN", "Ticket logged",
                                      opened.strftime(TS_FMT)))
    db.commit()
    return get_ticket(cur.lastrowid)


def assign(ticket_id: int, technician_id: int, now: datetime | None = None) -> dict:
    """Assign a ticket to an available technician in the same region with enough skill."""
    db = get_db()
    t = get_ticket(ticket_id)
    tech = db.execute("SELECT * FROM technician WHERE technician_id = ?",
                      (technician_id,)).fetchone()
    if tech is None:
        raise NotFound(f"Technician {technician_id} not found")
    site_region = db.execute("SELECT region_id FROM site WHERE site_id = ?",
                             (t["site_id"],)).fetchone()[0]
    if not tech["is_available"]:
        raise RuleViolation("Technician is not available")
    if tech["region_id"] != site_region:
        raise RuleViolation("Technician must be based in the same region as the site")
    if not technician_can_take(t["priority"], tech["skill_level"]):
        raise RuleViolation(f"{t['priority']} tickets need a higher skill level")
    _change_status(t, "ASSIGNED", f"Assigned to {tech['staff_number']}", now,
                   extra_sql=", technician_id = ?", extra_params=(technician_id,))
    return get_ticket(ticket_id)


def change_status(ticket_id: int, new_status: str, note: str | None = None,
                  root_cause: str | None = None, now: datetime | None = None) -> dict:
    t = get_ticket(ticket_id)
    if new_status == "ASSIGNED":
        raise RuleViolation("Use the assign operation to assign a technician")
    if new_status == "RESOLVED" and not root_cause:
        raise RuleViolation("root_cause is required to resolve a ticket")
    extra_sql, extra = "", ()
    if new_status == "RESOLVED":
        extra_sql, extra = ", resolved_at = ?, root_cause = ?", (_now(now).strftime(TS_FMT), root_cause)
    elif new_status == "IN_PROGRESS" and t["status"] == "RESOLVED":
        extra_sql = ", resolved_at = NULL"          # re-opened
    _change_status(t, new_status, note, now, extra_sql, extra)
    return get_ticket(ticket_id)


def _change_status(t: dict, new_status: str, note: str | None, now,
                   extra_sql: str = "", extra_params: tuple = ()) -> None:
    try:
        check_transition(t["status"], new_status)
    except TransitionError as exc:
        raise RuleViolation(str(exc))
    db = get_db()
    db.execute(f"UPDATE fault_ticket SET status = ?{extra_sql} WHERE ticket_id = ?",
               (new_status, *extra_params, t["ticket_id"]))
    db.execute("INSERT INTO ticket_update (ticket_id, from_status, to_status, note, updated_at) "
               "VALUES (?,?,?,?,?)",
               (t["ticket_id"], t["status"], new_status, note, _now(now).strftime(TS_FMT)))
    db.commit()


def delete_cancelled_older_than(days: int) -> int:
    """Housekeeping: remove CANCELLED tickets older than *days*. Returns rows deleted."""
    db = get_db()
    cur = db.execute("DELETE FROM fault_ticket WHERE status = 'CANCELLED' "
                     "AND opened_at < datetime('now', ?)", (f"-{int(days)} days",))
    db.commit()
    return cur.rowcount


# ------------------------------------------------------------------ reports
def sla_report() -> list[dict]:
    """SLA compliance per region (tickets resolved MET vs BREACHED)."""
    sql = """SELECT region,
                    SUM(sla_state = 'MET')        AS met,
                    SUM(sla_state = 'BREACHED')   AS breached,
                    SUM(sla_state = 'WITHIN_SLA') AS open_within_sla,
                    ROUND(100.0 * SUM(sla_state = 'MET') /
                          NULLIF(SUM(sla_state IN ('MET','BREACHED')), 0), 1) AS compliance_pct
               FROM v_sla_status GROUP BY region ORDER BY region"""
    return [dict(r) for r in get_db().execute(sql).fetchall()]


def technician_workload() -> list[dict]:
    sql = """SELECT te.staff_number, te.full_name, r.code AS region,
                    COUNT(t.ticket_id) AS open_tickets
               FROM technician te
               JOIN region r ON r.region_id = te.region_id
               LEFT JOIN fault_ticket t ON t.technician_id = te.technician_id
                    AND t.status IN ('ASSIGNED','IN_PROGRESS')
              GROUP BY te.technician_id ORDER BY open_tickets DESC, te.full_name"""
    return [dict(r) for r in get_db().execute(sql).fetchall()]


def schedule_visit(site_id: int, technician_id: int, planned_date: str, visit_type: str) -> dict:
    db = get_db()
    try:
        datetime.strptime(planned_date, "%Y-%m-%d")
        cur = db.execute("INSERT INTO maintenance_visit (site_id, technician_id, planned_date, "
                         "visit_type) VALUES (?,?,?,?)",
                         (site_id, technician_id, planned_date, visit_type))
        db.commit()
    except ValueError:
        raise RuleViolation("planned_date must be YYYY-MM-DD")
    except sqlite3.IntegrityError as exc:
        db.rollback()
        if "UNIQUE" in str(exc):
            raise RuleViolation("Technician already has a visit on that date")
        raise RuleViolation(str(exc))
    return dict(db.execute("SELECT * FROM maintenance_visit WHERE visit_id = ?",
                           (cur.lastrowid,)).fetchone())
