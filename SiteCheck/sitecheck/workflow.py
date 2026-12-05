"""
Ticket life-cycle (finite state machine) and SLA calculation.

This module is deliberately free of any database or Flask code so that
it can be unit-tested in isolation.

    OPEN --> ASSIGNED --> IN_PROGRESS --> RESOLVED --> CLOSED
      |          |             |              |
      +----------+-------------+--> CANCELLED  +--> IN_PROGRESS (re-opened)
"""
from __future__ import annotations

from datetime import datetime, timedelta

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "OPEN":        {"ASSIGNED", "CANCELLED"},
    "ASSIGNED":    {"IN_PROGRESS", "OPEN", "CANCELLED"},
    "IN_PROGRESS": {"RESOLVED", "CANCELLED"},
    "RESOLVED":    {"CLOSED", "IN_PROGRESS"},
    "CLOSED":      set(),
    "CANCELLED":   set(),
}

# Minimum technician skill level per priority (P1 needs a senior technician)
MIN_SKILL = {"P1": 3, "P2": 2, "P3": 1, "P4": 1}

TS_FMT = "%Y-%m-%d %H:%M:%S"


class TransitionError(ValueError):
    """Raised when a requested status change is not allowed."""


def check_transition(current: str, new: str) -> None:
    """Raise TransitionError if moving from *current* to *new* is illegal."""
    if current not in ALLOWED_TRANSITIONS:
        raise TransitionError(f"Unknown status '{current}'.")
    if new not in ALLOWED_TRANSITIONS[current]:
        allowed = ", ".join(sorted(ALLOWED_TRANSITIONS[current])) or "none"
        raise TransitionError(f"Cannot move ticket from {current} to {new} (allowed: {allowed}).")


def sla_due(opened_at: datetime, sla_hours: int) -> datetime:
    """SLA deadline = time opened + SLA hours for the priority (24x7 clock)."""
    if sla_hours <= 0:
        raise ValueError("sla_hours must be positive")
    return opened_at + timedelta(hours=sla_hours)


def sla_state(sla_due_at: datetime, resolved_at: datetime | None, now: datetime) -> str:
    """Return MET, BREACHED or WITHIN_SLA."""
    if resolved_at is not None:
        return "MET" if resolved_at <= sla_due_at else "BREACHED"
    return "BREACHED" if now > sla_due_at else "WITHIN_SLA"


def remaining_minutes(sla_due_at: datetime, now: datetime) -> int:
    """Minutes left before breach (negative when already breached)."""
    return int((sla_due_at - now).total_seconds() // 60)


def technician_can_take(priority: str, skill_level: int) -> bool:
    return skill_level >= MIN_SKILL.get(priority, 1)
