-- Phase 4.5 services configuration: one row per month and service line, from the job list.
-- One row of jobs is one invoiced job. Revenue share uses the P&L month total as its denominator;
-- the monthly query has already checked that the job list adds up to that total.
SELECT j.month,
       j.line,
       count(*) AS jobs,
       sum(j.invoiced_cents) AS revenue,
       sum(j.staff_cents) AS staff,
       sum(j.subcontract_cents) AS subcontract,
       round(100.0 * (sum(j.invoiced_cents) - sum(j.staff_cents) - sum(j.subcontract_cents)) / sum(j.invoiced_cents), 2) AS margin_pct,
       round(100.0 * sum(j.invoiced_cents) /
             (SELECT sum(cents) FROM pl WHERE pl.month = j.month AND pl.category = 'revenue'), 2) AS share_pct
FROM jobs j
WHERE j.month < :stop_month
GROUP BY j.month, j.line
ORDER BY j.month, j.line;
