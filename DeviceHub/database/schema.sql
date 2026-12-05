-- =====================================================================
--  DeviceHub - IT Asset & Device Loan Management System
--  Database schema (DDL)                    Target DBMS: SQLite 3.x
--  Author : Learner (Occupational Certificate: Software Engineer)
--  Version: 1.2   Last updated: 2026-08-05
--
--  Normalised to Third Normal Form (3NF).
--  NOTE: All data used with this schema is fictitious test data.
--        No company, client or employee data is stored.
-- =====================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS loan;
DROP TABLE IF EXISTS asset;
DROP TABLE IF EXISTS asset_category;
DROP TABLE IF EXISTS employee;
DROP TABLE IF EXISTS department;

-- ---------------------------------------------------------------------
-- DEPARTMENT: an organisational unit that employees belong to.
-- ---------------------------------------------------------------------
CREATE TABLE department (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name            VARCHAR(80)  NOT NULL UNIQUE,
    cost_centre     VARCHAR(10)  NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- EMPLOYEE: a staff member who can borrow devices.
--   1 department : M employees
-- ---------------------------------------------------------------------
CREATE TABLE employee (
    employee_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    staff_number    VARCHAR(10)  NOT NULL UNIQUE,
    first_name      VARCHAR(50)  NOT NULL,
    last_name       VARCHAR(50)  NOT NULL,
    email           VARCHAR(120) NOT NULL UNIQUE,
    department_id   INTEGER      NOT NULL,
    is_active       INTEGER      NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    FOREIGN KEY (department_id) REFERENCES department(department_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- ASSET_CATEGORY: classification of devices (Laptop, Test Handset ...)
--   max_loan_days drives the default due date of a loan.
-- ---------------------------------------------------------------------
CREATE TABLE asset_category (
    category_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name            VARCHAR(50)  NOT NULL UNIQUE,
    max_loan_days   INTEGER      NOT NULL CHECK (max_loan_days BETWEEN 1 AND 365)
);

-- ---------------------------------------------------------------------
-- ASSET: a physical device that can be issued on loan.
--   1 category : M assets
-- ---------------------------------------------------------------------
CREATE TABLE asset (
    asset_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_tag       VARCHAR(12)  NOT NULL UNIQUE,          -- e.g. DH-000123
    serial_number   VARCHAR(40)  NOT NULL UNIQUE,
    make            VARCHAR(40)  NOT NULL,
    model           VARCHAR(60)  NOT NULL,
    category_id     INTEGER      NOT NULL,
    status          VARCHAR(12)  NOT NULL DEFAULT 'AVAILABLE'
                    CHECK (status IN ('AVAILABLE','ON_LOAN','REPAIR','RETIRED')),
    purchase_date   DATE         NOT NULL,
    purchase_cost   DECIMAL(10,2) NOT NULL CHECK (purchase_cost >= 0),
    FOREIGN KEY (category_id) REFERENCES asset_category(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- LOAN: the issuing of one asset to one employee.
--   1 asset : M loans (over time)   1 employee : M loans
--   An asset may have only ONE open loan (returned_at IS NULL) at a time,
--   enforced with a partial unique index below.
-- ---------------------------------------------------------------------
CREATE TABLE loan (
    loan_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id         INTEGER  NOT NULL,
    employee_id      INTEGER  NOT NULL,
    issued_at        DATETIME NOT NULL DEFAULT (datetime('now')),
    due_date         DATE     NOT NULL,
    returned_at      DATETIME,
    return_condition VARCHAR(10) CHECK (return_condition IN ('GOOD','DAMAGED','LOST')),
    notes            VARCHAR(255),
    FOREIGN KEY (asset_id)    REFERENCES asset(asset_id)       ON DELETE RESTRICT,
    FOREIGN KEY (employee_id) REFERENCES employee(employee_id) ON DELETE RESTRICT,
    CHECK (returned_at IS NULL OR returned_at >= issued_at)
);

CREATE UNIQUE INDEX ux_loan_one_open_per_asset ON loan(asset_id) WHERE returned_at IS NULL;
CREATE INDEX ix_loan_employee ON loan(employee_id);
CREATE INDEX ix_loan_due_date ON loan(due_date);
CREATE INDEX ix_asset_status  ON asset(status);

-- ---------------------------------------------------------------------
-- AUDIT_LOG: append-only trail of changes (POPIA / accountability).
-- ---------------------------------------------------------------------
CREATE TABLE audit_log (
    audit_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    entity       VARCHAR(30)  NOT NULL,
    entity_id    INTEGER      NOT NULL,
    action       VARCHAR(20)  NOT NULL,
    detail       VARCHAR(255),
    logged_at    DATETIME     NOT NULL DEFAULT (datetime('now'))
);

-- Trigger: keep asset.status in step with loans
CREATE TRIGGER trg_loan_issue AFTER INSERT ON loan
BEGIN
    UPDATE asset SET status = 'ON_LOAN' WHERE asset_id = NEW.asset_id;
    INSERT INTO audit_log(entity, entity_id, action, detail)
    VALUES ('loan', NEW.loan_id, 'ISSUE', 'asset ' || NEW.asset_id || ' to employee ' || NEW.employee_id);
END;

CREATE TRIGGER trg_loan_return AFTER UPDATE OF returned_at ON loan
WHEN NEW.returned_at IS NOT NULL AND OLD.returned_at IS NULL
BEGIN
    UPDATE asset
       SET status = CASE NEW.return_condition
                        WHEN 'DAMAGED' THEN 'REPAIR'
                        WHEN 'LOST'    THEN 'RETIRED'
                        ELSE 'AVAILABLE' END
     WHERE asset_id = NEW.asset_id;
    INSERT INTO audit_log(entity, entity_id, action, detail)
    VALUES ('loan', NEW.loan_id, 'RETURN', 'condition ' || COALESCE(NEW.return_condition,'GOOD'));
END;

-- Reporting view: overdue loans
CREATE VIEW v_overdue_loans AS
SELECT l.loan_id, a.asset_tag, a.make || ' ' || a.model AS device,
       e.staff_number, e.first_name || ' ' || e.last_name AS employee,
       d.name AS department, l.issued_at, l.due_date,
       CAST(julianday('now') - julianday(l.due_date) AS INTEGER) AS days_overdue
  FROM loan l
  JOIN asset a      ON a.asset_id = l.asset_id
  JOIN employee e   ON e.employee_id = l.employee_id
  JOIN department d ON d.department_id = e.department_id
 WHERE l.returned_at IS NULL AND date(l.due_date) < date('now');
