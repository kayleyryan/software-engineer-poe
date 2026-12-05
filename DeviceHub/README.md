# DeviceHub – IT Asset & Device Loan Management System

Workplace project 1 – Occupational Certificate: Software Engineer (SAQA 119458).
Developed by the learner as an independent practice project, under the oversight
of a workplace supervisor. **All data is fictitious test data – no company,
client or employee information is used.**

## Purpose
Replaces a manual spreadsheet process for issuing laptops, test handsets,
tablets, test SIM cards and routers to staff. Tracks who has which device,
when it is due back, its condition on return, and produces overdue and
departmental reports.

## Technology
| Layer        | Technology                         |
|--------------|------------------------------------|
| Language     | Python 3.12+                       |
| Web/API      | Flask 3 (REST + Jinja2 dashboard)  |
| Database     | SQLite 3 (triggers, view, indexes) |
| Testing      | pytest 8+                          |
| Version ctrl | Git (feature-branch workflow)      |

## Structure
```
DeviceHub/
├── devicehub/            application package
│   ├── __init__.py       app factory
│   ├── db.py             connection handling + init-db command
│   ├── services.py       business rules BR-01..BR-05
│   ├── api.py            REST endpoints (JSON)
│   ├── web.py            dashboard page
│   └── templates/dashboard.html
├── database/
│   ├── schema.sql        DDL (tables, constraints, triggers, view)
│   ├── seed_data.sql     fictitious test data
│   ├── queries.sql       SELECT/INSERT/UPDATE/DELETE/JOIN evidence
│   └── devicehub.sqlite  functioning, seeded database
└── tests/                35 automated tests (unit, API, non-functional)
```

## Running
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app devicehub init-db
flask --app devicehub run            # http://127.0.0.1:5000
python -m pytest -v                  # run the test suite
```

## Main API endpoints
| Method | URL                              | Purpose                    |
|--------|----------------------------------|----------------------------|
| GET    | /api/assets?status=&category=    | List / filter assets       |
| POST   | /api/assets                      | Register asset             |
| PATCH  | /api/assets/{id}/status          | Change status              |
| DELETE | /api/assets/{id}                 | Delete unused asset        |
| POST   | /api/loans                       | Issue device               |
| POST   | /api/loans/{id}/return           | Return device              |
| GET    | /api/reports/overdue             | Overdue loans              |
| GET    | /api/reports/departments         | Open loans per department  |
