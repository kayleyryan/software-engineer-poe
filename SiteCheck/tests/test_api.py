"""Functional tests through the HTTP API, plus non-functional checks."""
import time


def test_list_and_filter(client):
    assert len(client.get("/api/tickets").get_json()) == 5
    assert len(client.get("/api/tickets?region=GAU").get_json()) == 2
    assert len(client.get("/api/tickets?priority=P2").get_json()) == 2


def test_log_assign_progress_resolve(client):
    r = client.post("/api/tickets", json={"site_code": "SIM-KZN-0002", "category_id": 4,
                                          "priority": "P3",
                                          "description": "Air-conditioner unit tripped"})
    assert r.status_code == 201
    tid = r.get_json()["ticket_id"]
    assert client.post(f"/api/tickets/{tid}/assign", json={"technician_id": 4}).status_code == 200
    assert client.post(f"/api/tickets/{tid}/status", json={"status": "IN_PROGRESS"}).status_code == 200
    r = client.post(f"/api/tickets/{tid}/status",
                    json={"status": "RESOLVED", "root_cause": "Breaker reset"})
    assert r.get_json()["status"] == "RESOLVED"


def test_validation_errors_return_422(client):
    assert client.post("/api/tickets", json={}).status_code == 422
    assert client.post("/api/tickets/1/status", json={"status": "OPEN"}).status_code == 422
    assert client.post("/api/tickets/1/assign", data="x").status_code == 422


def test_not_found_404(client):
    assert client.get("/api/tickets/999").status_code == 404


def test_schedule_visit(client):
    r = client.post("/api/visits", json={"site_id": 5, "technician_id": 3,
                                         "planned_date": "2026-11-02",
                                         "visit_type": "PREVENTIVE"})
    assert r.status_code == 201
    r = client.post("/api/visits", json={"site_id": 5, "technician_id": 3,
                                         "planned_date": "02/11/2026",
                                         "visit_type": "PREVENTIVE"})
    assert r.status_code == 422


def test_reports(client):
    assert client.get("/api/reports/sla").status_code == 200
    assert client.get("/api/reports/workload").status_code == 200


# ----------------------------------------------------------- non-functional
def test_sql_injection_filter(client):
    r = client.get("/api/tickets?region=GAU' OR 1=1 --")
    assert r.status_code == 200 and r.get_json() == []


def test_performance_2000_tickets(client):
    for i in range(2000):
        client.post("/api/tickets", json={"site_code": "SIM-GAU-0001", "category_id": 1,
                                          "priority": "P4",
                                          "description": f"Load test ticket number {i}"})
    t = time.perf_counter()
    rows = client.get("/api/tickets").get_json()
    t1 = time.perf_counter() - t
    t = time.perf_counter()
    client.get("/api/reports/sla")
    t2 = time.perf_counter() - t
    print(f"\n[perf] list {len(rows)} tickets: {t1*1000:.1f} ms; SLA report: {t2*1000:.1f} ms")
    assert len(rows) == 2005 and t1 < 0.5 and t2 < 0.5
