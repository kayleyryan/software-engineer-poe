"""Unit tests for the ticket state machine and SLA maths (no database)."""
from datetime import datetime

import pytest

from sitecheck.workflow import (TransitionError, check_transition, remaining_minutes,
                                sla_due, sla_state, technician_can_take)

T0 = datetime(2026, 10, 20, 8, 0, 0)


@pytest.mark.parametrize("a,b", [("OPEN", "ASSIGNED"), ("ASSIGNED", "IN_PROGRESS"),
                                 ("IN_PROGRESS", "RESOLVED"), ("RESOLVED", "CLOSED"),
                                 ("RESOLVED", "IN_PROGRESS"), ("OPEN", "CANCELLED")])
def test_valid_transitions(a, b):
    check_transition(a, b)


@pytest.mark.parametrize("a,b", [("OPEN", "RESOLVED"), ("CLOSED", "OPEN"),
                                 ("CANCELLED", "OPEN"), ("IN_PROGRESS", "OPEN"),
                                 ("BOGUS", "OPEN")])
def test_invalid_transitions(a, b):
    with pytest.raises(TransitionError):
        check_transition(a, b)


@pytest.mark.parametrize("hours,expected", [(4, "2026-10-20 12:00"), (24, "2026-10-21 08:00"),
                                            (72, "2026-10-23 08:00")])
def test_sla_due(hours, expected):
    assert sla_due(T0, hours).strftime("%Y-%m-%d %H:%M") == expected


def test_sla_due_rejects_zero():
    with pytest.raises(ValueError):
        sla_due(T0, 0)


def test_sla_state_boundaries():
    due = datetime(2026, 10, 20, 12, 0)
    assert sla_state(due, due, T0) == "MET"                       # exactly on deadline
    assert sla_state(due, datetime(2026, 10, 20, 12, 0, 1), T0) == "BREACHED"
    assert sla_state(due, None, T0) == "WITHIN_SLA"
    assert sla_state(due, None, datetime(2026, 10, 20, 12, 1)) == "BREACHED"


def test_remaining_minutes():
    assert remaining_minutes(datetime(2026, 10, 20, 9, 30), T0) == 90
    assert remaining_minutes(T0, datetime(2026, 10, 20, 8, 30)) == -30


@pytest.mark.parametrize("prio,skill,ok", [("P1", 3, True), ("P1", 2, False),
                                           ("P2", 2, True), ("P2", 1, False), ("P4", 1, True)])
def test_skill_rules(prio, skill, ok):
    assert technician_can_take(prio, skill) is ok
