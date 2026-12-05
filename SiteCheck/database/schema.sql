-- =====================================================================
--  SiteCheck - Network Site Fault Logging & Maintenance Scheduling
--  Database schema (DDL)                    Target DBMS: SQLite 3.x
--  Version: 1.1   Last updated: 2026-11-11
--
--  Normalised to Third Normal Form (3NF).
--  NOTE: Site codes, locations and people are SIMULATED test data.
--        No real network, site or customer information is stored.
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_sla_status;
DROP TABLE IF EXISTS ticket_update;
DROP TABLE IF EXISTS maintenance_visit;
DROP TABLE IF EXISTS fault_ticket;
DROP TABLE IF EXISTS technician;
DROP TABLE IF EXISTS site;
DROP TABLE IF EXISTS fault_category;
DROP TABLE IF EXISTS priority_level;
DROP TABLE IF EXISTS region;

CREATE TABLE region (
    region_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    code         CHAR(3)      NOT NULL UNIQUE,      -- e.g. GAU, WCP
    name         VARCHAR(50)  NOT NULL UNIQUE
);

-- Lookup: priority drives the SLA (hours to resolve)
CREATE TABLE priority_level (
    priority     CHAR(2)      PRIMARY KEY,          -- P1..P4
    description  VARCHAR(40)  NOT NULL,
    sla_hours    INTEGER      NOT NULL CHECK (sla_hours > 0)
);

CREATE TABLE fault_category (
    category_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name         VARCHAR(50)  NOT NULL UNIQUE      -- Power, Transmission, ...
);

-- A (simulated) network site: 1 region : M sites
CREATE TABLE site (
    site_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    site_code    VARCHAR(12)  NOT NULL UNIQUE,      -- SIM-GAU-0001
    name         VARCHAR(80)  NOT NULL,
    region_id    INTEGER      NOT NULL REFERENCES region(region_id) ON DELETE RESTRICT,
    site_type    VARCHAR(10)  NOT NULL CHECK (site_type IN ('ROOFTOP','GREENFIELD','INDOOR')),
    latitude     REAL         CHECK (latitude  BETWEEN -35 AND -22),
    longitude    REAL         CHECK (longitude BETWEEN 16 AND 33),
    has_backup_power INTEGER  NOT NULL DEFAULT 0 CHECK (has_backup_power IN (0,1))
);

-- Field technician: 1 region : M technicians
CREATE TABLE technician (
    technician_id INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_number  VARCHAR(10) NOT NULL UNIQUE,
    full_name     VARCHAR(80) NOT NULL,
    region_id     INTEGER     NOT NULL REFERENCES region(region_id) ON DELETE RESTRICT,
    skill_level   INTEGER     NOT NULL CHECK (skill_level BETWEEN 1 AND 3),
    is_available  INTEGER     NOT NULL DEFAULT 1 CHECK (is_available IN (0,1))
);

-- Fault ticket: 1 site : M tickets, 1 technician : M tickets (optional)
CREATE TABLE fault_ticket (
    ticket_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_ref    VARCHAR(14) NOT NULL UNIQUE,      -- FT-2026-000001
    site_id       INTEGER     NOT NULL REFERENCES site(site_id) ON DELETE RESTRICT,
    category_id   INTEGER     NOT NULL REFERENCES fault_category(category_id),
    priority      CHAR(2)     NOT NULL REFERENCES priority_level(priority),
    description   VARCHAR(500) NOT NULL,
    status        VARCHAR(12) NOT NULL DEFAULT 'OPEN'
                  CHECK (status IN ('OPEN','ASSIGNED','IN_PROGRESS','RESOLVED','CLOSED','CANCELLED')),
    technician_id INTEGER     REFERENCES technician(technician_id) ON DELETE SET NULL,
    opened_at     DATETIME    NOT NULL,
    sla_due_at    DATETIME    NOT NULL,
    resolved_at   DATETIME,
    root_cause    VARCHAR(255),
    CHECK (resolved_at IS NULL OR resolved_at >= opened_at)
);
CREATE INDEX ix_ticket_status   ON fault_ticket(status);
CREATE INDEX ix_ticket_site     ON fault_ticket(site_id);
CREATE INDEX ix_ticket_tech     ON fault_ticket(technician_id);

-- Audit trail of every status change / note on a ticket (1 ticket : M updates)
CREATE TABLE ticket_update (
    update_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id    INTEGER     NOT NULL REFERENCES fault_ticket(ticket_id) ON DELETE CASCADE,
    from_status  VARCHAR(12),
    to_status    VARCHAR(12) NOT NULL,
    note         VARCHAR(255),
    updated_at   DATETIME    NOT NULL
);

-- Planned preventive maintenance: 1 site : M visits, 1 technician : M visits
CREATE TABLE maintenance_visit (
    visit_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id       INTEGER  NOT NULL REFERENCES site(site_id) ON DELETE CASCADE,
    technician_id INTEGER  NOT NULL REFERENCES technician(technician_id),
    planned_date  DATE     NOT NULL,
    visit_type    VARCHAR(20) NOT NULL CHECK (visit_type IN ('PREVENTIVE','BATTERY_CHECK','GENERATOR','AUDIT')),
    completed     INTEGER  NOT NULL DEFAULT 0 CHECK (completed IN (0,1)),
    UNIQUE (technician_id, planned_date)          -- one visit per technician per day
);

-- Reporting view: SLA status of each ticket
CREATE VIEW v_sla_status AS
SELECT t.ticket_ref, s.site_code, r.name AS region, t.priority, t.status,
       t.opened_at, t.sla_due_at, t.resolved_at,
       CASE
         WHEN t.resolved_at IS NOT NULL AND t.resolved_at <= t.sla_due_at THEN 'MET'
         WHEN t.resolved_at IS NOT NULL THEN 'BREACHED'
         WHEN datetime('now') > t.sla_due_at THEN 'BREACHED'
         ELSE 'WITHIN_SLA'
       END AS sla_state
  FROM fault_ticket t
  JOIN site s   ON s.site_id = t.site_id
  JOIN region r ON r.region_id = s.region_id
 WHERE t.status <> 'CANCELLED';
