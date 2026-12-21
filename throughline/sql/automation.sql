-- One local execution of the fixed reporting workflow, not one delivery.
-- Business records and practice account credentials live elsewhere.
CREATE TABLE IF NOT EXISTS automation_runs (
    id INTEGER PRIMARY KEY,
    started_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'incomplete', 'failed')),
    step TEXT NOT NULL,
    cutoff TEXT,
    added INTEGER NOT NULL DEFAULT 0 CHECK (added >= 0),
    finished_at TEXT,
    duration_ms INTEGER CHECK (duration_ms >= 0),
    message TEXT NOT NULL DEFAULT '',
    recovery TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_run
ON automation_runs (status) WHERE status = 'running';

-- A retry starts a new row. Only the active attempt can change.
CREATE TRIGGER IF NOT EXISTS keep_finished_runs BEFORE UPDATE ON automation_runs
WHEN OLD.status <> 'running'
BEGIN SELECT RAISE(ABORT, 'completed runs cannot be edited'); END;

CREATE TRIGGER IF NOT EXISTS keep_run_history BEFORE DELETE ON automation_runs
BEGIN SELECT RAISE(ABORT, 'run history cannot be deleted'); END;

-- The three backtests that gate each run (automation-rule.md). One row per replay
-- in a disposable copy; a failed backtest means the live workflow did not run.
CREATE TABLE IF NOT EXISTS automation_backtests (
    run_id INTEGER NOT NULL REFERENCES automation_runs (id),
    attempt INTEGER NOT NULL CHECK (attempt BETWEEN 1 AND 3),
    scenario TEXT NOT NULL CHECK (scenario IN ('scratch', 'saved', 'repeat')),
    status TEXT NOT NULL CHECK (status IN ('pass', 'fail')),
    step TEXT NOT NULL,
    cutoff TEXT,
    added INTEGER NOT NULL DEFAULT 0 CHECK (added >= 0),
    duration_ms INTEGER CHECK (duration_ms >= 0),
    message TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (run_id, attempt)
);

CREATE TRIGGER IF NOT EXISTS keep_backtests BEFORE UPDATE ON automation_backtests
BEGIN SELECT RAISE(ABORT, 'backtest results cannot be edited'); END;

CREATE TRIGGER IF NOT EXISTS keep_backtest_history BEFORE DELETE ON automation_backtests
BEGIN SELECT RAISE(ABORT, 'backtest results cannot be deleted'); END;
