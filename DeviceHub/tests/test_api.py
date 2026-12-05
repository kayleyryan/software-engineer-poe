"""Integration (functional) tests through the REST API."""


def test_get_assets(client):
    r = client.get("/api/assets")
    assert r.status_code == 200 and len(r.get_json()) == 10


def test_create_asset_and_fetch(client):
    body = {"asset_tag": "DH-000011", "serial_number": "SN-NEW-1", "make": "HP",
            "model": "EliteBook 840", "category_id": 1,
            "purchase_date": "2026-08-01", "purchase_cost": 23500}
    r = client.post("/api/assets", json=body)
    assert r.status_code == 201
    new_id = r.get_json()["asset_id"]
    assert client.get(f"/api/assets/{new_id}").get_json()["status"] == "AVAILABLE"


def test_create_asset_missing_fields(client):
    r = client.post("/api/assets", json={"asset_tag": "DH-000012"})
    assert r.status_code == 400 and "Missing" in r.get_json()["error"]


def test_issue_and_return_loan_flow(client):
    r = client.post("/api/loans", json={"asset_id": 3, "employee_id": 1})
    assert r.status_code == 201
    loan_id = r.get_json()["loan_id"]
    assert client.get("/api/assets/3").get_json()["status"] == "ON_LOAN"
    r = client.post(f"/api/loans/{loan_id}/return", json={"condition": "GOOD"})
    assert r.status_code == 200
    assert client.get("/api/assets/3").get_json()["status"] == "AVAILABLE"


def test_issue_loan_bad_payload(client):
    assert client.post("/api/loans", json={"asset_id": "abc"}).status_code == 400
    assert client.post("/api/loans", data="not json").status_code == 400


def test_not_found(client):
    assert client.get("/api/assets/9999").status_code == 404


def test_change_status_of_on_loan_asset_conflict(client):
    r = client.patch("/api/assets/2/status", json={"status": "REPAIR"})
    assert r.status_code == 409


def test_delete_unused_asset(client):
    assert client.delete("/api/assets/9").status_code == 204
    assert client.get("/api/assets/9").status_code == 404


def test_overdue_report(client):
    rows = client.get("/api/reports/overdue").get_json()
    # loans 3 (due 2026-07-24) and 5 (due 2026-08-04) are open and past due
    assert {r["asset_tag"] for r in rows} >= {"DH-000004", "DH-000008"}


def test_dashboard_renders(client):
    r = client.get("/?status=ON_LOAN")
    assert r.status_code == 200 and b"DH-000002" in r.data
