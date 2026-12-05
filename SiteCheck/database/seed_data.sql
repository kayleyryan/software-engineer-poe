-- =====================================================================
--  SiteCheck - SIMULATED seed / test data. Site codes are fictitious
--  (prefix SIM-) and coordinates are approximate town centres only.
-- =====================================================================
PRAGMA foreign_keys = ON;

INSERT INTO region (code, name) VALUES
 ('GAU','Gauteng'), ('WCP','Western Cape'), ('KZN','KwaZulu-Natal'), ('EAC','Eastern Cape');

INSERT INTO priority_level (priority, description, sla_hours) VALUES
 ('P1','Critical - site down', 4),
 ('P2','Major - service degraded', 8),
 ('P3','Minor - no service impact', 24),
 ('P4','Informational / cosmetic', 72);

INSERT INTO fault_category (name) VALUES
 ('Power'), ('Transmission'), ('Radio Equipment'), ('Environmental / Cooling'),
 ('Security / Access'), ('Civil / Structural');

INSERT INTO site (site_code, name, region_id, site_type, latitude, longitude, has_backup_power) VALUES
 ('SIM-GAU-0001','Midrand Rooftop A',     1,'ROOFTOP',   -25.99, 28.13, 1),
 ('SIM-GAU-0002','Centurion Greenfield',  1,'GREENFIELD',-25.86, 28.19, 1),
 ('SIM-GAU-0003','Soweto Mall Indoor',    1,'INDOOR',    -26.26, 27.86, 0),
 ('SIM-WCP-0001','Bellville Rooftop',     2,'ROOFTOP',   -33.90, 18.63, 1),
 ('SIM-WCP-0002','Stellenbosch Hill',     2,'GREENFIELD',-33.93, 18.86, 0),
 ('SIM-KZN-0001','Umhlanga Rooftop',      3,'ROOFTOP',   -29.72, 31.08, 1),
 ('SIM-KZN-0002','Pietermaritzburg West', 3,'GREENFIELD',-29.60, 30.38, 0),
 ('SIM-EAC-0001','Gqeberha Central',      4,'ROOFTOP',   -33.96, 25.60, 1);

INSERT INTO technician (staff_number, full_name, region_id, skill_level, is_available) VALUES
 ('T2001','Mandla Zungu',     1, 3, 1),
 ('T2002','Busisiwe Sithole', 1, 2, 1),
 ('T2003','Riaan Pretorius',  2, 3, 1),
 ('T2004','Nomsa Cele',       3, 2, 1),
 ('T2005','Lwazi Mbeki',      4, 1, 1),
 ('T2006','Karabo Seane',     1, 1, 0);

INSERT INTO fault_ticket (ticket_ref, site_id, category_id, priority, description, status,
                          technician_id, opened_at, sla_due_at, resolved_at, root_cause) VALUES
 ('FT-2026-000001',1,1,'P1','Mains power failure, site on battery','CLOSED',1,
  '2026-09-28 06:10:00','2026-09-28 10:10:00','2026-09-28 09:05:00','Municipal outage - generator deployed'),
 ('FT-2026-000002',4,2,'P2','Microwave link flapping','RESOLVED',3,
  '2026-10-01 13:00:00','2026-10-01 21:00:00','2026-10-02 08:30:00','Misaligned dish after storm'),
 ('FT-2026-000003',6,4,'P3','High shelter temperature alarm','IN_PROGRESS',4,
  '2026-10-05 09:20:00','2026-10-06 09:20:00',NULL,NULL),
 ('FT-2026-000004',2,5,'P3','Perimeter gate lock damaged','ASSIGNED',2,
  '2026-10-06 11:45:00','2026-10-07 11:45:00',NULL,NULL),
 ('FT-2026-000005',8,3,'P2','Sector 2 radio unit alarm','OPEN',NULL,
  '2026-10-07 07:30:00','2026-10-07 15:30:00',NULL,NULL);

INSERT INTO ticket_update (ticket_id, from_status, to_status, note, updated_at) VALUES
 (1,NULL,'OPEN','Ticket logged by NOC (simulated)','2026-09-28 06:10:00'),
 (1,'OPEN','ASSIGNED','Assigned to T2001','2026-09-28 06:20:00'),
 (1,'ASSIGNED','IN_PROGRESS','Technician en route','2026-09-28 06:45:00'),
 (1,'IN_PROGRESS','RESOLVED','Generator connected','2026-09-28 09:05:00'),
 (1,'RESOLVED','CLOSED','Confirmed stable','2026-09-28 12:00:00'),
 (2,NULL,'OPEN','Logged','2026-10-01 13:00:00'),
 (2,'OPEN','ASSIGNED','Assigned to T2003','2026-10-01 13:30:00'),
 (2,'ASSIGNED','IN_PROGRESS',NULL,'2026-10-02 06:00:00'),
 (2,'IN_PROGRESS','RESOLVED','Dish realigned','2026-10-02 08:30:00');

INSERT INTO maintenance_visit (site_id, technician_id, planned_date, visit_type, completed) VALUES
 (1,1,'2026-10-12','BATTERY_CHECK',1),
 (2,2,'2026-10-13','PREVENTIVE',1),
 (3,1,'2026-10-14','AUDIT',0),
 (4,3,'2026-10-15','GENERATOR',0),
 (6,4,'2026-10-16','PREVENTIVE',0),
 (3,6,'2026-10-19','AUDIT',0);
