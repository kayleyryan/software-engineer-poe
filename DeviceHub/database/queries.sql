-- =====================================================================
--  DeviceHub - Data manipulation evidence (WM-02-WE02)
--  Each statement is labelled  -- [ID] description
-- =====================================================================

-- [DH-S1] SELECT: all available laptops, cheapest first
SELECT asset_tag, make, model, purchase_cost
  FROM asset
 WHERE status = 'AVAILABLE'
   AND category_id = (SELECT category_id FROM asset_category WHERE name = 'Laptop')
 ORDER BY purchase_cost;

-- [DH-S2] SELECT with aggregate: number of assets and total value per status
SELECT status, COUNT(*) AS assets, ROUND(SUM(purchase_cost), 2) AS total_value
  FROM asset
 GROUP BY status
 ORDER BY assets DESC;

-- [DH-I1] INSERT: register a new test handset
INSERT INTO asset (asset_tag, serial_number, make, model, category_id, purchase_date, purchase_cost)
VALUES ('DH-000011', 'SN-HS-50077', 'Nokia', 'G42 5G', 2, '2026-08-05', 4599.00);

-- [DH-I2] INSERT: issue the new handset to employee E10006 (trigger sets status ON_LOAN)
INSERT INTO loan (asset_id, employee_id, issued_at, due_date, notes)
VALUES ((SELECT asset_id FROM asset WHERE asset_tag = 'DH-000011'),
        (SELECT employee_id FROM employee WHERE staff_number = 'E10006'),
        '2026-08-06 09:00:00', '2026-08-20', 'Regression testing of USSD menus (simulated)');

-- [DH-U1] UPDATE: record the return of the Test SIM loan (trigger frees the asset)
UPDATE loan
   SET returned_at = '2026-08-06 14:30:00', return_condition = 'GOOD'
 WHERE asset_id = (SELECT asset_id FROM asset WHERE asset_tag = 'DH-000008')
   AND returned_at IS NULL;

-- [DH-U2] UPDATE: 10% price correction on all Samsung handsets bought in 2025
UPDATE asset
   SET purchase_cost = ROUND(purchase_cost * 0.9, 2)
 WHERE make = 'Samsung' AND category_id = 2 AND purchase_date LIKE '2025-%';

-- [DH-D1] DELETE: remove an asset captured in error (never loaned)
INSERT INTO asset (asset_tag, serial_number, make, model, category_id, purchase_date, purchase_cost)
VALUES ('DH-000099', 'SN-ERROR-1', 'Unknown', 'Captured in error', 3, '2026-08-06', 0);
DELETE FROM asset
 WHERE asset_tag = 'DH-000099'
   AND asset_id NOT IN (SELECT asset_id FROM loan);

-- [DH-D2] DELETE: purge audit entries older than 7 years (retention policy)
DELETE FROM audit_log WHERE logged_at < datetime('now', '-7 years');

-- [DH-J1] INNER JOIN (4 tables): who currently has which device
SELECT e.staff_number, e.first_name || ' ' || e.last_name AS employee, d.name AS department,
       a.asset_tag, a.make || ' ' || a.model AS device, l.issued_at, l.due_date
  FROM loan l
  JOIN employee e   ON e.employee_id   = l.employee_id
  JOIN department d ON d.department_id = e.department_id
  JOIN asset a      ON a.asset_id      = l.asset_id
 WHERE l.returned_at IS NULL
 ORDER BY l.due_date;

-- [DH-J2] LEFT JOIN: every category with its number of assets (including zero)
SELECT c.name AS category, c.max_loan_days, COUNT(a.asset_id) AS assets
  FROM asset_category c
  LEFT JOIN asset a ON a.category_id = c.category_id
 GROUP BY c.category_id
 ORDER BY assets DESC;

-- [DH-J3] LEFT JOIN + anti-join: employees who have NEVER borrowed a device
SELECT e.staff_number, e.first_name || ' ' || e.last_name AS employee
  FROM employee e
  LEFT JOIN loan l ON l.employee_id = e.employee_id
 WHERE l.loan_id IS NULL
 ORDER BY e.staff_number;
