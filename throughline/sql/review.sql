-- Change :scope via `python3 -m throughline review R02`. Never join two
-- scopes on the request code alone. These are the last eight routine weeks.
SELECT w.week, w.requests, w.closed, w.open, w.canceled, w.reopened,
       CASE WHEN i.known >= b.minimum_group THEN i.known END AS visit_times,
       CASE WHEN i.known >= b.minimum_group THEN i.median_hours END AS median_h,
       CASE WHEN i.known >= b.minimum_group THEN i.p90_hours END AS p90_h
FROM weekly_maintenance w
LEFT JOIN weekly_intervals i ON i.scope = w.scope AND i.week = w.week
    AND i.work_type = w.work_type AND i.urgency = w.urgency AND i.stage = 'first_visit'
CROSS JOIN batch b
WHERE w.scope = :scope AND w.urgency = 'routine'
  AND w.week IN (SELECT week FROM weeks ORDER BY week DESC LIMIT 8)
  AND w.requests >= b.minimum_group
ORDER BY w.week DESC;
