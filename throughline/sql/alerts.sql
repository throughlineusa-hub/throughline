-- One organization's alert history, kept in its own data folder (alerts.sqlite).
-- Business figures stay in history.sqlite; this file holds what monitoring found
-- and what people did about it. Evidence, checks and events can only be added.

-- One row per reporting cutoff and rule settings evaluated, including checks
-- that needed no action. `digest` fingerprints every finding at that cutoff.
CREATE TABLE IF NOT EXISTS evaluations (
    cutoff TEXT NOT NULL,
    settings TEXT NOT NULL,
    checks INTEGER NOT NULL CHECK (checks >= 0),
    problem INTEGER NOT NULL, missing INTEGER NOT NULL, withheld INTEGER NOT NULL,
    no_action INTEGER NOT NULL, held INTEGER NOT NULL,
    digest TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    run_id INTEGER,
    PRIMARY KEY (cutoff, settings)
);

CREATE TABLE IF NOT EXISTS checks (
    cutoff TEXT NOT NULL,
    settings TEXT NOT NULL,
    key TEXT NOT NULL,
    rule TEXT NOT NULL,
    kpi TEXT NOT NULL,
    scope TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL CHECK (kind IN ('problem', 'missing', 'withheld', 'no_action', 'held')),
    title TEXT NOT NULL,
    PRIMARY KEY (cutoff, settings, key),
    FOREIGN KEY (cutoff, settings) REFERENCES evaluations
);

-- Additive: keep older Phase 2 evaluations and evidence under their original settings.
CREATE TABLE IF NOT EXISTS rule_versions (
    settings TEXT PRIMARY KEY,
    engine TEXT NOT NULL,
    rules TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS check_evidence (
    cutoff TEXT NOT NULL,
    settings TEXT NOT NULL,
    key TEXT NOT NULL,
    digest TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY (cutoff, settings, key),
    FOREIGN KEY (cutoff, settings, key) REFERENCES checks
);
-- A return to an earlier configuration must select that evaluation, not the newest insert.
CREATE TABLE IF NOT EXISTS selected_evaluation (
    cutoff TEXT PRIMARY KEY,
    settings TEXT NOT NULL,
    FOREIGN KEY (cutoff, settings) REFERENCES evaluations
);
CREATE TRIGGER IF NOT EXISTS keep_versions BEFORE UPDATE ON rule_versions
BEGIN SELECT RAISE(ABORT, 'recorded rules cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_version_rows BEFORE DELETE ON rule_versions
BEGIN SELECT RAISE(ABORT, 'recorded rules cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS keep_check_evidence BEFORE UPDATE ON check_evidence
BEGIN SELECT RAISE(ABORT, 'check evidence cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_check_evidence_rows BEFORE DELETE ON check_evidence
BEGIN SELECT RAISE(ABORT, 'check evidence cannot be deleted'); END;

-- One row per condition: the same rule, property, subject and kind. A repeated
-- reporting run updates this row; it never creates a second alert.
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    rule TEXT NOT NULL,
    kpi TEXT NOT NULL,
    label TEXT NOT NULL,
    family TEXT NOT NULL,
    scope TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL CHECK (kind IN ('problem', 'missing', 'withheld')),
    reason TEXT NOT NULL,
    title TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('high', 'medium', 'low')),
    status TEXT NOT NULL CHECK (status IN ('new', 'acknowledged', 'under_review', 'resolved', 'reopened')),
    first_cutoff TEXT NOT NULL,
    first_detected_at TEXT NOT NULL,
    last_cutoff TEXT NOT NULL,
    last_detected_at TEXT NOT NULL,
    present INTEGER NOT NULL DEFAULT 1 CHECK (present IN (0, 1)),
    checked_cutoff TEXT NOT NULL,
    resolved_at TEXT,
    resolved_cutoff TEXT,
    resolution TEXT,
    resolution_note TEXT,
    reopened INTEGER NOT NULL DEFAULT 0 CHECK (reopened >= 0),
    CHECK (first_cutoff <= last_cutoff AND last_cutoff <= checked_cutoff),
    CHECK ((status = 'resolved') = (resolved_at IS NOT NULL AND resolution IS NOT NULL))
);

CREATE TRIGGER IF NOT EXISTS keep_alerts BEFORE DELETE ON alerts
BEGIN SELECT RAISE(ABORT, 'alerts cannot be deleted'); END;

-- The verified evidence behind each detection, one row per cutoff and settings.
CREATE TABLE IF NOT EXISTS evidence (
    alert_id INTEGER NOT NULL REFERENCES alerts (id),
    cutoff TEXT NOT NULL,
    settings TEXT NOT NULL,
    digest TEXT NOT NULL,
    body TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    run_id INTEGER,
    PRIMARY KEY (alert_id, cutoff, settings)
);

CREATE TRIGGER IF NOT EXISTS keep_evidence BEFORE UPDATE ON evidence
BEGIN SELECT RAISE(ABORT, 'recorded evidence cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_evidence_rows BEFORE DELETE ON evidence
BEGIN SELECT RAISE(ABORT, 'recorded evidence cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS keep_checks BEFORE UPDATE ON checks
BEGIN SELECT RAISE(ABORT, 'recorded checks cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_check_rows BEFORE DELETE ON checks
BEGIN SELECT RAISE(ABORT, 'recorded checks cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS keep_evaluations BEFORE UPDATE ON evaluations
BEGIN SELECT RAISE(ABORT, 'recorded evaluations cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_evaluation_rows BEFORE DELETE ON evaluations
BEGIN SELECT RAISE(ABORT, 'recorded evaluations cannot be deleted'); END;

-- The audit trail: every detection, status change, priority change and note.
CREATE TABLE IF NOT EXISTS alert_events (
    id INTEGER PRIMARY KEY,
    alert_id INTEGER NOT NULL REFERENCES alerts (id),
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN
        ('detected', 'detected_again', 'not_detected', 'returned', 'reopened', 'status', 'priority', 'note')),
    from_status TEXT,
    to_status TEXT,
    cutoff TEXT,
    note TEXT NOT NULL DEFAULT '',
    run_id INTEGER
);

CREATE TRIGGER IF NOT EXISTS keep_events BEFORE UPDATE ON alert_events
BEGIN SELECT RAISE(ABORT, 'the audit trail cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_event_rows BEFORE DELETE ON alert_events
BEGIN SELECT RAISE(ABORT, 'the audit trail cannot be deleted'); END;

-- An organization admin's adjustments to the fictional rule file, within its limits.
CREATE TABLE IF NOT EXISTS rule_settings (
    rule TEXT PRIMARY KEY,
    setting TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rule_changes (
    id INTEGER PRIMARY KEY,
    rule TEXT NOT NULL,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    before TEXT NOT NULL,
    after TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS keep_rule_changes BEFORE UPDATE ON rule_changes
BEGIN SELECT RAISE(ABORT, 'rule changes cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS keep_rule_change_rows BEFORE DELETE ON rule_changes
BEGIN SELECT RAISE(ABORT, 'rule changes cannot be deleted'); END;
