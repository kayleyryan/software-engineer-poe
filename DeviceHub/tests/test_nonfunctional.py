"""
Non-functional tests: performance, security and data integrity.
"""
import time

from devicehub.db import get_db


def test_sql_injection_in_filter_is_harmless(client):
    r = client.get("/api/assets?category=Laptop' OR '1'='1")
    assert r.status_code == 200 and r.get_json() == []          # treated as literal text
    assert len(client.get("/api/assets").get_json()) == 10      # table intact


def test_html_is_escaped_in_dashboard(client):
    client.post("/api/assets", json={"asset_tag": "DH-000020", "serial_number": "X1",
                "make": "<script>alert(1)</script>", "model": "m", "category_id": 1,
                "purchase_date": "2026-01-01", "purchase_cost": 1})
    page = client.get("/").data
    assert b"<script>alert(1)</script>" not in page and b"&lt;script&gt;" in page


def test_foreign_key_enforced(app):
    import sqlite3, pytest
    with app.app_context():
        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute("INSERT INTO employee (staff_number, first_name, last_name, "
                             "email, department_id) VALUES ('E9','a','b','c@x',999)")


def test_one_open_loan_per_asset_enforced_by_db(app):
    import sqlite3, pytest
    with app.app_context():
        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute("INSERT INTO loan (asset_id, employee_id, due_date) "
                             "VALUES (2, 5, '2026-12-01')")


def test_list_5000_assets_under_500ms(app, client):
    with app.app_context():
        db = get_db()
        db.executemany(
            "INSERT INTO asset (asset_tag, serial_number, make, model, category_id, "
            "purchase_date, purchase_cost) VALUES (?,?,?,?,?,?,?)",
            [(f"DH-{100000+i}", f"PERF-{i}", "Make", "Model", 1 + i % 5, "2026-01-01", 100)
             for i in range(5000)])
        db.commit()
    start = time.perf_counter()
    r = client.get("/api/assets")
    elapsed = time.perf_counter() - start
    print(f"\n[perf] GET /api/assets with {len(r.get_json())} rows: {elapsed*1000:.1f} ms")
    assert r.status_code == 200 and elapsed < 0.5


def test_100_sequential_loan_requests_under_2s(client):
    start = time.perf_counter()
    for _ in range(100):
        client.get("/api/reports/departments")
    elapsed = time.perf_counter() - start
    print(f"\n[perf] 100 x GET /api/reports/departments: {elapsed*1000:.1f} ms")
    assert elapsed < 2.0
