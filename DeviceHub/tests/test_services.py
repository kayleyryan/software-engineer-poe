"""Unit tests for the service layer (business rules BR-01 .. BR-05)."""
from datetime import date

import pytest

from devicehub import services
from devicehub.services import ValidationError

TODAY = date(2026, 8, 10)


def test_list_assets_returns_all_seeded(ctx):
    assert len(services.list_assets()) == 10


def test_filter_assets_by_status(ctx):
    on_loan = services.list_assets(status="ON_LOAN")
    assert {a["asset_tag"] for a in on_loan} == {"DH-000002", "DH-000004", "DH-000008"}


def test_filter_unknown_status_rejected(ctx):
    with pytest.raises(ValidationError):
        services.list_assets(status="BROKEN")


def test_issue_loan_sets_status_and_default_due_date(ctx):           # BR-04
    loan = services.issue_loan(3, 5, today=TODAY)
    assert loan["due_date"] == "2026-11-08"          # Laptop: 90 days
    assert services.get_asset(3)["status"] == "ON_LOAN"


def test_cannot_issue_unavailable_asset(ctx):                        # BR-01
    with pytest.raises(ValidationError) as e:
        services.issue_loan(2, 5, today=TODAY)
    assert e.value.status == 409


def test_inactive_employee_cannot_borrow(ctx):                       # BR-02
    from devicehub.db import get_db
    get_db().execute("UPDATE employee SET is_active = 0 WHERE employee_id = 5")
    with pytest.raises(ValidationError, match="inactive"):
        services.issue_loan(3, 5, today=TODAY)


def test_max_open_loans_enforced(ctx):                               # BR-03
    for asset_id in (1, 3, 5):
        services.issue_loan(asset_id, 9, today=TODAY)
    with pytest.raises(ValidationError, match="open loans"):
        services.issue_loan(7, 9, today=TODAY)


@pytest.mark.parametrize("due", ["2026-08-10", "2026-08-30", "10/09/2026"])
def test_invalid_due_dates_rejected(ctx, due):                       # BR-04 boundaries
    # Test Handset max = 14 days -> latest valid due date 2026-08-24
    with pytest.raises(ValidationError):
        services.issue_loan(5, 6, due_date=due, today=TODAY)


def test_due_date_on_upper_boundary_accepted(ctx):
    loan = services.issue_loan(5, 6, due_date="2026-08-24", today=TODAY)
    assert loan["due_date"] == "2026-08-24"


@pytest.mark.parametrize("cond,expected", [("GOOD", "AVAILABLE"),
                                           ("DAMAGED", "REPAIR"),
                                           ("LOST", "RETIRED")])
def test_return_updates_asset_status(ctx, cond, expected):           # BR-05
    services.return_loan(2, cond)
    assert services.get_asset(2)["status"] == expected


def test_double_return_rejected(ctx):
    services.return_loan(2)
    with pytest.raises(ValidationError, match="already"):
        services.return_loan(2)


def test_create_asset_validates_tag(ctx):
    with pytest.raises(ValidationError, match="format"):
        services.create_asset({"asset_tag": "X-1", "serial_number": "S", "make": "m",
                               "model": "m", "category_id": 1,
                               "purchase_date": "2026-01-01", "purchase_cost": 1})


def test_duplicate_serial_rejected(ctx):
    with pytest.raises(ValidationError) as e:
        services.create_asset({"asset_tag": "DH-000099", "serial_number": "SN-LT-88213",
                               "make": "m", "model": "m", "category_id": 1,
                               "purchase_date": "2026-01-01", "purchase_cost": 1})
    assert e.value.status == 409


def test_delete_asset_with_history_blocked(ctx):
    with pytest.raises(ValidationError, match="history"):
        services.delete_asset(1)


def test_department_report_totals(ctx):
    rows = {r["department"]: r for r in services.loans_per_department()}
    assert rows["Software Development"]["open_loans"] == 1
    assert rows["Network Operations"]["open_loans"] == 1
    assert rows["Quality Assurance"]["open_loans"] == 1
