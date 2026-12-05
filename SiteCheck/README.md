# SiteCheck – Network Site Fault Logging & Maintenance Scheduling

Workplace project 2 – Occupational Certificate: Software Engineer (SAQA 119458).
Independent practice project completed under the oversight of a workplace
supervisor. **All sites, technicians and tickets are SIMULATED. Site codes use
the prefix `SIM-` and do not correspond to any real network infrastructure.**

## Purpose
Allows a network operations team to log faults at (simulated) cell sites,
assign them to field technicians according to region and skill level, move
each ticket through a controlled life-cycle, measure SLA compliance and plan
preventive maintenance visits.

## Technology
Python 3.12+, Flask 3 (REST API), SQLite 3, pytest.

## Structure
```
SiteCheck/
├── sitecheck/
│   ├── __init__.py      app factory
│   ├── db.py            connection + init-db
│   ├── workflow.py      ticket state machine + SLA maths (pure functions)
│   ├── repository.py    data access + business rules
│   └── api.py           REST endpoints
├── database/            schema.sql, seed_data.sql, queries.sql, sitecheck.sqlite
└── tests/               41 automated tests
```

## Running
```bash
pip install -r requirements.txt
flask --app sitecheck init-db
flask --app sitecheck run
python -m pytest -v
```

## Ticket life-cycle
`OPEN → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED` (any open state → `CANCELLED`;
`RESOLVED → IN_PROGRESS` re-opens).

## SLA per priority
| Priority | Meaning                   | SLA      |
|----------|---------------------------|----------|
| P1       | Critical – site down      | 4 hours  |
| P2       | Major – service degraded  | 8 hours  |
| P3       | Minor – no service impact | 24 hours |
| P4       | Informational             | 72 hours |
