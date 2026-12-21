-- Phase 4.5 services configuration: one row per month before the cutoff month (:stop_month, YYYY-MM).
-- One row of pl is one P&L category (and service line for revenue) in one month, in whole cents.
-- A category with no row gives NULL, never zero, so an unknown total stays unknown.
-- Gross margin = (revenue − staff time − subcontractors) ÷ revenue × 100 (methods/services-margin-diagnostic.json).
WITH months AS (
    SELECT DISTINCT month FROM pl WHERE month < :stop_month
),
totals AS (
    SELECT m.month,
           (SELECT sum(cents) FROM pl WHERE pl.month = m.month AND category = 'revenue') AS revenue,
           (SELECT sum(cents) FROM pl WHERE pl.month = m.month AND category = 'direct_labor') AS direct_labor,
           (SELECT sum(cents) FROM pl WHERE pl.month = m.month AND category = 'subcontract') AS subcontract,
           (SELECT sum(cents) FROM pl WHERE pl.month = m.month AND category = 'overhead') AS overhead,
           (SELECT cents FROM client_totals c WHERE c.month = m.month AND measure = 'gross_profit') AS client_gross_profit,
           (SELECT cents FROM client_totals c WHERE c.month = m.month AND measure = 'total_revenue') AS client_total_revenue,
           (SELECT count(*) FROM jobs j WHERE j.month = m.month) AS jobs,
           (SELECT sum(invoiced_cents) FROM jobs j WHERE j.month = m.month) AS jobs_invoiced,
           (SELECT sum(staff_cents) FROM jobs j WHERE j.month = m.month) AS jobs_staff,
           (SELECT sum(subcontract_cents) FROM jobs j WHERE j.month = m.month) AS jobs_subcontract
    FROM months m
)
SELECT month,
       revenue,
       direct_labor,
       subcontract,
       direct_labor + subcontract AS direct_cost,
       revenue - direct_labor - subcontract AS gross_profit,
       CASE WHEN revenue > 0 THEN round(100.0 * (revenue - direct_labor - subcontract) / revenue, 2) END AS gross_margin_pct,
       client_gross_profit,
       CASE WHEN revenue > 0 THEN round(100.0 * client_gross_profit / revenue, 2) END AS client_gross_margin_pct,
       overhead,
       jobs,
       coalesce(jobs_invoiced = revenue AND jobs_staff = direct_labor AND jobs_subcontract = subcontract
                AND client_total_revenue = revenue, 0) AS reconciled
FROM totals
ORDER BY month;
