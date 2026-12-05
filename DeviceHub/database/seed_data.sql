-- =====================================================================
--  DeviceHub - seed / test data (DML: INSERT)
--  ALL DATA BELOW IS FICTITIOUS AND GENERATED FOR TESTING ONLY.
-- =====================================================================
PRAGMA foreign_keys = ON;

INSERT INTO department (name, cost_centre) VALUES
 ('Software Development', 'CC-1001'),
 ('Quality Assurance',    'CC-1002'),
 ('Service Desk',         'CC-1003'),
 ('Network Operations',   'CC-1004'),
 ('Training Academy',     'CC-1005');

INSERT INTO employee (staff_number, first_name, last_name, email, department_id) VALUES
 ('E10001', 'Thabo',    'Mokoena',  'thabo.mokoena@example.test',   1),
 ('E10002', 'Lerato',   'Nkosi',    'lerato.nkosi@example.test',    1),
 ('E10003', 'Pieter',   'van Wyk',  'pieter.vanwyk@example.test',   2),
 ('E10004', 'Ayesha',   'Patel',    'ayesha.patel@example.test',    2),
 ('E10005', 'Sipho',    'Dlamini',  'sipho.dlamini@example.test',   3),
 ('E10006', 'Naledi',   'Khumalo',  'naledi.khumalo@example.test',  3),
 ('E10007', 'Johan',    'Botha',    'johan.botha@example.test',     4),
 ('E10008', 'Zanele',   'Mthembu',  'zanele.mthembu@example.test',  4),
 ('E10009', 'Kagiso',   'Molefe',   'kagiso.molefe@example.test',   5),
 ('E10010', 'Fatima',   'Adams',    'fatima.adams@example.test',    5);

INSERT INTO asset_category (name, max_loan_days) VALUES
 ('Laptop',          90),
 ('Test Handset',    14),
 ('Tablet',          30),
 ('Test SIM Card',    7),
 ('Mobile Router',   30);

INSERT INTO asset (asset_tag, serial_number, make, model, category_id, status, purchase_date, purchase_cost) VALUES
 ('DH-000001', 'SN-LT-88213', 'Lenovo',  'ThinkPad T14',     1, 'AVAILABLE', '2025-02-10', 21999.00),
 ('DH-000002', 'SN-LT-88214', 'Lenovo',  'ThinkPad T14',     1, 'AVAILABLE', '2025-02-10', 21999.00),
 ('DH-000003', 'SN-LT-55102', 'Dell',    'Latitude 5440',    1, 'AVAILABLE', '2024-11-03', 19450.00),
 ('DH-000004', 'SN-HS-30011', 'Samsung', 'Galaxy A35',       2, 'AVAILABLE', '2025-05-19',  6999.00),
 ('DH-000005', 'SN-HS-30012', 'Samsung', 'Galaxy A35',       2, 'AVAILABLE', '2025-05-19',  6999.00),
 ('DH-000006', 'SN-HS-41870', 'Apple',   'iPhone 15',        2, 'AVAILABLE', '2025-01-22', 17999.00),
 ('DH-000007', 'SN-TB-77001', 'Samsung', 'Galaxy Tab A9',    3, 'AVAILABLE', '2025-03-14',  4299.00),
 ('DH-000008', 'SN-SIM-00091','Generic', 'Test SIM (LTE)',   4, 'AVAILABLE', '2026-01-08',    10.00),
 ('DH-000009', 'SN-SIM-00092','Generic', 'Test SIM (5G)',    4, 'AVAILABLE', '2026-01-08',    10.00),
 ('DH-000010', 'SN-RT-12009', 'Huawei',  'B535 LTE Router',  5, 'REPAIR',    '2023-09-30',  1899.00);

-- Historic and open loans (triggers update asset.status automatically)
INSERT INTO loan (asset_id, employee_id, issued_at, due_date) VALUES
 (1, 1, '2026-06-01 08:30:00', '2026-08-30'),
 (2, 2, '2026-07-01 09:00:00', '2026-09-29'),
 (4, 3, '2026-07-10 10:15:00', '2026-07-24'),
 (6, 4, '2026-07-20 11:00:00', '2026-08-03'),
 (8, 7, '2026-07-28 13:45:00', '2026-08-04');
-- Return loan 1 in good condition and loan 4 with damage
UPDATE loan SET returned_at = '2026-07-15 16:00:00', return_condition = 'GOOD' WHERE loan_id = 1;
-- Return one with damage -> asset goes to REPAIR via trigger
UPDATE loan SET returned_at = '2026-08-02 15:00:00', return_condition = 'DAMAGED' WHERE loan_id = 4;
