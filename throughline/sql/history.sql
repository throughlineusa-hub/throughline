-- Each receipt covers a complete cumulative export. Never sum the cumulative
-- totals down the page: only the added columns describe new business rows.
CREATE VIEW import_history AS
SELECT b.stop_exclusive, b.layout, b.loaded_at_utc, b.rule_version,
       r.loaded_rows AS requests, r.inserted_rows AS new_requests,
       e.source_rows AS event_rows, e.source_rows - e.loaded_rows AS duplicates,
       e.loaded_rows AS events, e.inserted_rows AS new_events,
       m.loaded_rows AS property_months, m.inserted_rows AS new_property_months
FROM batches b
JOIN sources r ON b.stop_exclusive = r.stop_exclusive AND r.filename = 'requests.csv'
JOIN sources e ON b.stop_exclusive = e.stop_exclusive AND e.filename = 'events.csv'
JOIN sources m ON b.stop_exclusive = m.stop_exclusive AND m.filename = 'monthly.csv';

PRAGMA user_version = 1;
