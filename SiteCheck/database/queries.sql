-- =====================================================================
--  SiteCheck - Data manipulation evidence (WM-02-WE02)
-- =====================================================================

-- [SC-S1] SELECT: open P1/P2 tickets ordered by SLA deadline
SELECT ticket_ref, priority, status, opened_at, sla_due_at
  FROM fault_ticket
 WHERE status NOT IN ('RESOLVED','CLOSED','CANCELLED')
   AND priority IN ('P1','P2')
 ORDER BY sla_due_at;

-- [SC-S2] SELECT with CASE: average resolution time in hours for resolved tickets
SELECT priority,
       COUNT(*) AS resolved,
       ROUND(AVG((julianday(resolved_at) - julianday(opened_at)) * 24), 2) AS avg_hours
  FROM fault_ticket
 WHERE resolved_at IS NOT NULL
 GROUP BY priority;

-- [SC-I1] INSERT: log a new P2 transmission fault at SIM-KZN-0002 (SLA = 8h)
INSERT INTO fault_ticket (ticket_ref, site_id, category_id, priority, description,
                          opened_at, sla_due_at)
VALUES ('FT-2026-000006',
        (SELECT site_id FROM site WHERE site_code = 'SIM-KZN-0002'),
        (SELECT category_id FROM fault_category WHERE name = 'Transmission'),
        'P2', 'Fibre link down - intermittent packet loss',
        '2026-10-21 10:00:00', datetime('2026-10-21 10:00:00', '+8 hours'));

-- [SC-I2] INSERT multiple rows: schedule next week's preventive visits
INSERT INTO maintenance_visit (site_id, technician_id, planned_date, visit_type) VALUES
 (5, 3, '2026-10-26', 'PREVENTIVE'),
 (7, 4, '2026-10-27', 'BATTERY_CHECK'),
 (8, 5, '2026-10-28', 'GENERATOR');

-- [SC-U1] UPDATE: assign the new ticket to the KZN technician and log the change
UPDATE fault_ticket
   SET status = 'ASSIGNED',
       technician_id = (SELECT technician_id FROM technician WHERE staff_number = 'T2004')
 WHERE ticket_ref = 'FT-2026-000006' AND status = 'OPEN';
INSERT INTO ticket_update (ticket_id, from_status, to_status, note, updated_at)
SELECT ticket_id, 'OPEN', 'ASSIGNED', 'Assigned to T2004', '2026-10-21 10:15:00'
  FROM fault_ticket WHERE ticket_ref = 'FT-2026-000006';

-- [SC-U2] UPDATE: mark all past preventive visits as completed
UPDATE maintenance_visit SET completed = 1
 WHERE planned_date <= '2026-10-14' AND completed = 0;

-- [SC-D1] DELETE: cancel and remove a duplicate ticket (CASCADE removes its updates)
UPDATE fault_ticket SET status = 'CANCELLED' WHERE ticket_ref = 'FT-2026-000005';
DELETE FROM fault_ticket WHERE ticket_ref = 'FT-2026-000005' AND status = 'CANCELLED';

-- [SC-D2] DELETE: remove maintenance visits for a decommissioned technician that are not completed
DELETE FROM maintenance_visit
 WHERE completed = 0
   AND technician_id IN (SELECT technician_id FROM technician WHERE is_available = 0);

-- [SC-J1] INNER JOIN (5 tables): full open-ticket worklist
SELECT t.ticket_ref, s.site_code, r.name AS region, c.name AS category,
       t.priority, t.status, COALESCE(te.full_name, '-- unassigned --') AS technician
  FROM fault_ticket t
  JOIN site s            ON s.site_id      = t.site_id
  JOIN region r          ON r.region_id    = s.region_id
  JOIN fault_category c  ON c.category_id  = t.category_id
  LEFT JOIN technician te ON te.technician_id = t.technician_id
 WHERE t.status IN ('OPEN','ASSIGNED','IN_PROGRESS')
 ORDER BY t.priority, t.sla_due_at;

-- [SC-J2] JOIN with aggregation: tickets and SLA compliance per region (uses view)
SELECT region, COUNT(*) AS tickets,
       SUM(sla_state = 'MET') AS met, SUM(sla_state = 'BREACHED') AS breached
  FROM v_sla_status
 GROUP BY region
 ORDER BY tickets DESC;

-- [SC-J3] Self-referencing ordered JOIN: ticket history timeline for FT-2026-000001
SELECT t.ticket_ref, u.updated_at, COALESCE(u.from_status, '(new)') AS from_status,
       u.to_status, u.note
  FROM ticket_update u
  JOIN fault_ticket t ON t.ticket_id = u.ticket_id
 WHERE t.ticket_ref = 'FT-2026-000001'
 ORDER BY u.updated_at;
