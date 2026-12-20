-- One fictional firm per database. The original demo has one batch; history
-- keeps a receipt for each cutoff and stores each business record just once.
CREATE TABLE batches (
    firm TEXT NOT NULL CHECK (firm = 'FICTIONAL'),
    rule_version TEXT NOT NULL,
    first_week TEXT NOT NULL,
    stop_exclusive TEXT NOT NULL PRIMARY KEY,
    minimum_group INTEGER NOT NULL CHECK (minimum_group > 0),
    layout TEXT NOT NULL,
    loaded_at_utc TEXT
);

CREATE VIEW batch AS
SELECT firm, rule_version, first_week, stop_exclusive, minimum_group
FROM batches ORDER BY stop_exclusive DESC LIMIT 1;

CREATE TABLE sources (
    stop_exclusive TEXT NOT NULL REFERENCES batches,
    filename TEXT NOT NULL,
    source_rows INTEGER NOT NULL,
    loaded_rows INTEGER NOT NULL,
    inserted_rows INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    PRIMARY KEY (stop_exclusive, filename),
    CHECK (source_rows >= loaded_rows AND loaded_rows >= inserted_rows AND inserted_rows >= 0)
);

CREATE TABLE scopes (
    scope TEXT PRIMARY KEY,
    portfolio TEXT NOT NULL,
    basis TEXT NOT NULL CHECK (basis IN ('homes', 'sq_ft', 'common_area')),
    stock INTEGER CHECK (stock > 0),
    CHECK ((basis = 'common_area') = (stock IS NULL))
);

CREATE TABLE weeks (
    week TEXT PRIMARY KEY,
    cutoff TEXT NOT NULL
);

CREATE TABLE requests (
    scope TEXT NOT NULL REFERENCES scopes,
    request TEXT NOT NULL,
    week TEXT NOT NULL REFERENCES weeks,
    work_type TEXT NOT NULL CHECK (work_type IN ('repair', 'common_repair')),
    urgency TEXT NOT NULL CHECK (urgency IN ('routine', 'urgent')),
    PRIMARY KEY (scope, request)
);

CREATE TABLE events (
    scope TEXT NOT NULL,
    request TEXT NOT NULL,
    sequence INTEGER NOT NULL CHECK (sequence > 0),
    step TEXT NOT NULL CHECK (step IN
        ('created', 'acknowledged', 'assigned', 'visited', 'completed', 'reopened', 'canceled')),
    occurred_at TEXT NOT NULL,
    PRIMARY KEY (scope, request, sequence),
    FOREIGN KEY (scope, request) REFERENCES requests
);

-- Counts, not people. Occupied/vacant/unknown are all in the scope's basis.
CREATE TABLE monthly (
    scope TEXT NOT NULL REFERENCES scopes,
    month TEXT NOT NULL,
    occupied INTEGER NOT NULL CHECK (occupied >= 0),
    vacant INTEGER NOT NULL CHECK (vacant >= 0),
    unknown INTEGER NOT NULL CHECK (unknown >= 0),
    expiring INTEGER CHECK (expiring >= 0),
    renewed INTEGER CHECK (renewed BETWEEN 0 AND expiring),
    move_outs INTEGER CHECK (move_outs >= 0),
    signed INTEGER CHECK (signed >= 0),
    unleased INTEGER CHECK (unleased >= 0),
    made_ready INTEGER CHECK (made_ready >= 0),
    rent_due_cents INTEGER CHECK (rent_due_cents >= 0),
    rent_collected_cents INTEGER CHECK (rent_collected_cents >= 0),
    invitations INTEGER CHECK (invitations >= 0),
    responses INTEGER CHECK (responses BETWEEN 0 AND invitations),
    score_sum INTEGER CHECK (score_sum BETWEEN responses AND 5 * responses),
    PRIMARY KEY (scope, month),
    CHECK ((expiring IS NULL) = (renewed IS NULL)),
    CHECK ((rent_due_cents IS NULL) = (rent_collected_cents IS NULL)),
    CHECK ((invitations IS NULL) = (responses IS NULL) AND
           (responses IS NULL) = (score_sum IS NULL))
);

CREATE TABLE durations (
    scope TEXT NOT NULL,
    month TEXT NOT NULL,
    measure TEXT NOT NULL CHECK (measure IN ('to_lease', 'make_ready')),
    days INTEGER NOT NULL CHECK (days >= 0),
    frequency INTEGER NOT NULL CHECK (frequency > 0),
    PRIMARY KEY (scope, month, measure, days),
    FOREIGN KEY (scope, month) REFERENCES monthly
);
