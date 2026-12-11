-- Riverside Medical Centre - Verified SQLite Reporting & Diagnostic Queries
-- Covers Pass, Merit, and Distinction SQL requirements (CPS7003)

PRAGMA foreign_keys = ON;

-- 1. Multi-table JOIN with filtering (WHERE) and sorting (ORDER BY)
SELECT
    a.appointment_id,
    a.appointment_date,
    a.appointment_time,
    a.status,
    p.patient_id,
    p.first_name || ' ' || p.last_name AS patient_name,
    s.first_name || ' ' || s.last_name AS clinician_name,
    sv.name AS service_name,
    sv.fee,
    a.reason_for_visit,
    a.outcome,
    a.administrative_notes
FROM appointments a
JOIN patients p ON a.patient_id = p.patient_id
JOIN staffs s ON a.staff_id = s.staff_id
JOIN services sv ON a.service_id = sv.service_id
WHERE a.status IN ('Scheduled', 'Confirmed', 'Completed')
ORDER BY a.appointment_date DESC, a.appointment_time DESC;

-- 2. Clinic-wide aggregate summary (COUNT, SUM, AVG, MIN, MAX)
SELECT
    COUNT(a.appointment_id) AS total_appointments,
    SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_appointments,
    SUM(CASE WHEN a.status IN ('Scheduled', 'Confirmed') THEN 1 ELSE 0 END) AS upcoming_appointments,
    COALESCE(SUM(CASE WHEN a.status = 'Completed' THEN sv.fee ELSE 0.0 END), 0.0) AS completed_revenue,
    ROUND(AVG(sv.fee), 2) AS avg_booked_fee,
    MIN(sv.fee) AS min_booked_fee,
    MAX(sv.fee) AS max_booked_fee
FROM appointments a
JOIN services sv ON a.service_id = sv.service_id;

-- 3. Staff workload and revenue (LEFT JOIN + GROUP BY + HAVING + ORDER BY)
SELECT
    s.staff_id,
    s.first_name || ' ' || s.last_name AS clinician_name,
    COUNT(a.appointment_id) AS total_appointments,
    SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
    COALESCE(SUM(CASE WHEN a.status = 'Completed' THEN sv.fee ELSE 0.0 END), 0.0) AS completed_revenue
FROM staffs s
LEFT JOIN appointments a ON s.staff_id = a.staff_id
LEFT JOIN services sv ON a.service_id = sv.service_id
GROUP BY s.staff_id, s.first_name, s.last_name
HAVING COUNT(a.appointment_id) >= 1
ORDER BY total_appointments DESC, s.last_name ASC;

-- 4. Service utilisation and revenue (LEFT JOIN + GROUP BY + HAVING)
SELECT
    sv.service_id,
    sv.name AS service_name,
    sv.fee,
    COUNT(a.appointment_id) AS total_bookings,
    COALESCE(SUM(CASE WHEN a.status = 'Completed' THEN sv.fee ELSE 0.0 END), 0.0) AS completed_revenue
FROM services sv
LEFT JOIN appointments a ON sv.service_id = a.service_id
GROUP BY sv.service_id, sv.name, sv.fee
HAVING COUNT(a.appointment_id) >= 1
ORDER BY total_bookings DESC, sv.name ASC;

-- 5. Appointment status breakdown (GROUP BY status)
SELECT
    a.status,
    COUNT(a.appointment_id) AS appointment_count,
    ROUND(SUM(sv.fee), 2) AS total_associated_fee
FROM appointments a
JOIN services sv ON a.service_id = sv.service_id
GROUP BY a.status
ORDER BY appointment_count DESC;

-- 6. Subquery: Patients flagged for follow-up without a subsequent linked appointment
SELECT
    p.patient_id,
    p.first_name || ' ' || p.last_name AS patient_name,
    a.appointment_id AS completed_appointment_id,
    a.next_appointment_date
FROM patients p
JOIN appointments a ON p.patient_id = a.patient_id
WHERE a.follow_up_required = 1
  AND NOT EXISTS (
      SELECT 1
      FROM appointments follow_up
      WHERE follow_up.previous_appointment_id = a.appointment_id
  );

-- 7. Staff roles and service providers (JOIN eliminating N+1 lookups)
SELECT
    s.staff_id,
    s.first_name || ' ' || s.last_name AS staff_name,
    GROUP_CONCAT(DISTINCT r.role_name) AS assigned_roles,
    GROUP_CONCAT(DISTINCT sv.name) AS provided_services
FROM staffs s
LEFT JOIN staff_roles sr ON s.staff_id = sr.staff_id
LEFT JOIN roles r ON sr.role_id = r.role_id
LEFT JOIN service_providers sp ON s.staff_id = sp.staff_id
LEFT JOIN services sv ON sp.service_id = sv.service_id
GROUP BY s.staff_id, s.first_name, s.last_name
ORDER BY s.staff_id;

-- 8. Index verification using EXPLAIN QUERY PLAN
EXPLAIN QUERY PLAN
SELECT appointment_id, appointment_date, appointment_time, status
FROM appointments
WHERE patient_id = 'PAT001';

EXPLAIN QUERY PLAN
SELECT appointment_id
FROM appointments
WHERE staff_id = 'STF001'
  AND appointment_date = '2026-12-10'
  AND appointment_time = '09:30';
