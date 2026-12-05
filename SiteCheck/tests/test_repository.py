"""Integration tests: repository functions against a real SQLite database."""
from datetime import datetime

import pytest

from sitecheck import repository as repo

NOW = datetime(2026, 10, 20, 8, 0, 0)


def test_log_fault_generates_ref_and_sla(ctx):
    t = repo.log_fault("SIM-GAU-0003", 1, "P1", "Site down after load-shedding", now=NOW)
    assert t["ticket_ref"] == "FT-2026-000006"
    assert t["sla_due_at"] == "2026-10-20 12:00:00"
    assert t["status"] == "OPEN" and t["history"][0]["to_status"] == "OPEN"


def test_log_fault_validation(ctx):
    with pytest.raises(repo.RuleViolation):
        repo.log_fault("SIM-GAU-0003", 1, "P1", "short", now=NOW)
    with pytest.raises(repo.RuleViolation):
        repo.log_fault("SIM-GAU-0003", 1, "P9", "valid description here", now=NOW)
    with pytest.raises(repo.NotFound):
        repo.log_fault("SIM-XXX-9999", 1, "P1", "valid description here", now=NOW)


def test_full_lifecycle(ctx):
    t = repo.log_fault("SIM-GAU-0001", 2, "P2", "Fibre backhaul down", now=NOW)
    tid = t["ticket_id"]
    repo.assign(tid, 2, now=NOW)                                     # skill 2, GAU
    repo.change_status(tid, "IN_PROGRESS", now=NOW)
    repo.change_status(tid, "RESOLVED", root_cause="Fibre cut repaired", now=NOW)
    t = repo.change_status(tid, "CLOSED", now=NOW)
    assert t["status"] == "CLOSED"
    assert [h["to_status"] for h in t["history"]] == ["OPEN", "ASSIGNED", "IN_PROGRESS",
                                                      "RESOLVED", "CLOSED"]


def test_assign_rules(ctx):
    t = repo.log_fault("SIM-GAU-0001", 1, "P1", "Critical power fault", now=NOW)
    with pytest.raises(repo.RuleViolation, match="skill"):
        repo.assign(t["ticket_id"], 2)                               # skill 2 < 3
    with pytest.raises(repo.RuleViolation, match="region"):
        repo.assign(t["ticket_id"], 3)                               # WCP technician
    with pytest.raises(repo.RuleViolation, match="available"):
        repo.assign(t["ticket_id"], 6)                               # unavailable


def test_resolve_requires_root_cause(ctx):
    with pytest.raises(repo.RuleViolation, match="root_cause"):
        repo.change_status(3, "RESOLVED")


def test_illegal_transition(ctx):
    with pytest.raises(repo.RuleViolation, match="Cannot move"):
        repo.change_status(5, "CLOSED")


def test_reopen_clears_resolved_at(ctx):
    t = repo.change_status(2, "IN_PROGRESS", note="Alarm returned")
    assert t["resolved_at"] is None


def test_sla_report(ctx):
    rows = {r["region"]: r for r in repo.sla_report()}
    assert rows["Gauteng"]["met"] == 1
    assert rows["Western Cape"]["breached"] == 1
    assert rows["Western Cape"]["compliance_pct"] == 0.0


def test_workload(ctx):
    rows = {r["staff_number"]: r["open_tickets"] for r in repo.technician_workload()}
    assert rows["T2002"] == 1 and rows["T2004"] == 1 and rows["T2001"] == 0


def test_double_booking_visit_rejected(ctx):
    with pytest.raises(repo.RuleViolation, match="already has a visit"):
        repo.schedule_visit(5, 1, "2026-10-12", "PREVENTIVE")


def test_delete_cancelled(ctx):
    repo.change_status(5, "CANCELLED", note="Duplicate")
    assert repo.delete_cancelled_older_than(0) == 1
    with pytest.raises(repo.NotFound):
        repo.get_ticket(5)
