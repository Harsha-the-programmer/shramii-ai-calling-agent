-- Tomorrow's schedule, listed by technician.
SELECT t.name      AS technician,
       s.label     AS slot,
       c.name      AS customer,
       v.appliance AS appliance,
       v.status    AS status,
       sc.reason   AS reason
FROM schedule sc
JOIN technicians t ON t.id = sc.technician_id
JOIN slots s       ON s.id = sc.slot_id
JOIN visits v      ON v.id = sc.visit_id
JOIN customers c   ON c.id = v.customer_id
WHERE sc.active
  AND sc.visit_date = CURRENT_DATE + 1
ORDER BY t.name, s.start_time;
