-- One local execution of the KPI monitoring workflow (monitoring.sqlite).
-- Operational facts only: no property codes, values or alert text, so ThroughLine
-- operators can read it to monitor software health without business records.
CREATE TABLE IF NOT EXISTS monitoring_runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'incomplete', 'failed')),
    step TEXT NOT NULL,
    cutoff TEXT,
    finished_at TEXT,
    duration_ms INTEGER CHECK (duration_ms >= 0),
    backtest_ms INTEGER CHECK (backtest_ms >= 0),
    cutoffs INTEGER NOT NULL DEFAULT 0,
    checks INTEGER NOT NULL DEFAULT 0,
    new_alerts INTEGER NOT NULL DEFAULT 0,
    reopened INTEGER NOT NULL DEFAULT 0,
    evidence INTEGER NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT '',
    recovery TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_monitoring_run
ON monitoring_runs (status) WHERE status = 'running';

CREATE TRIGGER IF NOT EXISTS keep_finished_monitoring_runs BEFORE UPDATE ON monitoring_runs
WHEN OLD.status <> 'running'
BEGIN SELECT RAISE(ABORT, 'completed runs cannot be edited'); END;

CREATE TRIGGER IF NOT EXISTS keep_monitoring_history BEFORE DELETE ON monitoring_runs
BEGIN SELECT RAISE(ABORT, 'run history cannot be deleted'); END;

-- The three backtests that gate each run (automation-rule.md).
CREATE TABLE IF NOT EXISTS monitoring_backtests (
    run_id INTEGER NOT NULL REFERENCES monitoring_runs (id),
    attempt INTEGER NOT NULL CHECK (attempt BETWEEN 1 AND 3),
    scenario TEXT NOT NULL CHECK (scenario IN ('scratch', 'saved', 'repeat')),
    status TEXT NOT NULL CHECK (status IN ('pass', 'fail')),
    step TEXT NOT NULL,
    duration_ms INTEGER CHECK (duration_ms >= 0),
    message TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (run_id, attempt)
);

CREATE TRIGGER IF NOT EXISTS keep_monitoring_backtests BEFORE UPDATE ON monitoring_backtests
BEGIN SELECT RAISE(ABORT, 'backtest results cannot be edited'); END;

CREATE TRIGGER IF NOT EXISTS keep_monitoring_backtest_history BEFORE DELETE ON monitoring_backtests
BEGIN SELECT RAISE(ABORT, 'backtest results cannot be deleted'); END;
