-- Freeze each intake cohort at the following Monday, even if the extract
-- contains a later closure. Validated timestamps share one explicit offset.
CREATE VIEW request_facts AS
WITH history AS (
    SELECT r.*, w.cutoff, e.sequence, e.step,
           CAST(strftime('%s', e.occurred_at) AS INTEGER) AS seconds,
           row_number() OVER (
               PARTITION BY r.scope, r.request ORDER BY e.sequence DESC
           ) AS last_rank
    FROM requests r JOIN weeks w USING (week)
    JOIN events e USING (scope, request)
    WHERE e.occurred_at < w.cutoff
)
SELECT scope, request, week, cutoff, work_type, urgency,
       CASE max(CASE WHEN last_rank = 1 THEN step END)
           WHEN 'completed' THEN 'closed'
           WHEN 'canceled' THEN 'canceled'
           ELSE 'open'
       END AS status,
       max(step = 'reopened') AS reopened,
       min(CASE WHEN step = 'created' THEN seconds END) AS created,
       min(CASE WHEN step = 'acknowledged' THEN seconds END) AS acknowledged,
       min(CASE WHEN step = 'assigned' THEN seconds END) AS assigned,
       min(CASE WHEN step = 'visited' THEN seconds END) AS visited,
       max(CASE WHEN step = 'completed' AND last_rank = 1 THEN seconds END) AS completed
FROM history GROUP BY scope, request, week, cutoff, work_type, urgency;

CREATE VIEW weekly_maintenance AS
SELECT scope, week, cutoff, work_type, urgency, count(*) AS requests,
       sum(status = 'closed') AS closed, sum(status = 'open') AS open,
       sum(status = 'canceled') AS canceled, sum(reopened) AS reopened,
       sum(status = 'closed' AND visited IS NULL) AS missing_visit,
       round(100.0 * sum(status = 'closed' AND visited IS NULL)
             / nullif(sum(status = 'closed'), 0), 1) AS missing_visit_pct
FROM request_facts GROUP BY scope, week, cutoff, work_type, urgency;

-- Compare the same eight intake weeks as the first-visit chart. Sum each
-- cohort's status at its own cutoff, not the backlog at the end of a month.
CREATE VIEW review_periods AS
WITH calendar AS (
    SELECT week, row_number() OVER (ORDER BY week DESC) AS recency
    FROM weeks
)
SELECT scope, work_type, urgency, min(week) AS start_week, max(cutoff) AS stop_exclusive,
       sum(requests) AS requests, sum(closed) AS closed, sum(open) AS open,
       sum(canceled) AS canceled, sum(reopened) AS reopened
FROM weekly_maintenance JOIN calendar USING (week) CROSS JOIN batch
WHERE urgency = 'routine' AND recency <= 8 AND requests >= minimum_group
GROUP BY scope, work_type, urgency, (recency - 1) / 4
HAVING count(*) = 4;

-- One row per eligible request and stage, including NULL for missing times.
-- Sort known values first so that missing records cannot shift a percentile.
CREATE VIEW weekly_intervals AS
WITH stages(stage) AS (VALUES ('response'), ('assignment'), ('first_visit'),
                                ('after_visit'), ('completion')),
elapsed AS (
    SELECT scope, week, work_type, urgency, stage,
           CASE stage
               WHEN 'response' THEN acknowledged - created
               WHEN 'assignment' THEN assigned - created
               WHEN 'first_visit' THEN visited - assigned
               WHEN 'after_visit' THEN completed - visited
               WHEN 'completion' THEN completed - created
           END AS seconds
    FROM request_facts CROSS JOIN stages
    WHERE status = 'closed' OR (status = 'open' AND stage = 'response')
),
ranked AS (
    SELECT *, count(seconds) OVER cohort AS n,
           row_number() OVER (cohort ORDER BY seconds IS NULL, seconds) AS pos
    FROM elapsed WINDOW cohort AS (PARTITION BY scope, week, work_type, urgency, stage)
)
SELECT scope, week, work_type, urgency, stage, count(*) AS eligible,
       count(seconds) AS known, count(*) - count(seconds) AS missing,
       -- 36 seconds = one hundredth of an hour. Round the count of hundredths
       -- first so exact half steps (e.g. 44.275 h) round up on each machine.
       round(avg(CASE WHEN pos IN ((n+1)/2, (n+2)/2) THEN seconds END) / 36.0) / 100 AS median_hours,
       round(max(CASE WHEN pos = (9*n+9)/10 THEN seconds END) / 36.0) / 100 AS p90_hours
FROM ranked GROUP BY scope, week, work_type, urgency, stage;

-- Each bin contains a number of completed cycles. Select the bin(s) that
-- contain the central ranks, not the middle of the distinct day values.
CREATE VIEW cycle_medians AS
WITH bins AS (
    SELECT *, sum(frequency) OVER cohort AS n,
           sum(frequency) OVER (cohort ORDER BY days) AS last_rank
    FROM durations WINDOW cohort AS (PARTITION BY scope, month, measure)
)
SELECT scope, month, measure, avg(days) AS median_days
FROM bins
WHERE last_rank >= (n+1)/2 AND last_rank - frequency < (n+2)/2
GROUP BY scope, month, measure;

-- Join the two cycle summaries only after reducing each to one row per
-- scope/month. Otherwise a join could multiply the rent and occupancy totals.
CREATE VIEW monthly_metrics AS
SELECT m.*, s.basis, s.stock, occupied + vacant AS known,
       round(100.0 * occupied / nullif(occupied + vacant, 0), 1) AS occupancy_pct,
       round(100.0 * vacant / nullif(occupied + vacant, 0), 1) AS vacancy_pct,
       round(100.0 * renewed / nullif(expiring, 0), 1) AS renewal_pct,
       round(100.0 * move_outs / nullif(stock, 0), 1) AS turnover_pct,
       l.median_days AS days_to_lease, r.median_days AS days_to_ready,
       round(100.0 * rent_collected_cents / nullif(rent_due_cents, 0), 1) AS collection_pct,
       round(1.0 * score_sum / nullif(responses, 0), 2) AS satisfaction,
       round(100.0 * responses / nullif(invitations, 0), 1) AS response_pct
FROM monthly m JOIN scopes s USING (scope)
LEFT JOIN cycle_medians l ON l.scope = m.scope AND l.month = m.month AND l.measure = 'to_lease'
LEFT JOIN cycle_medians r ON r.scope = m.scope AND r.month = m.month AND r.measure = 'make_ready';
