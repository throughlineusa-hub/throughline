"""Saved organizations, users, property assignments and an audit trail.

The accounts database is a local SQLite file (default build/throughline/accounts.sqlite).
It survives a server restart. It never holds client records: property figures stay in
each organization's own data folder, which this module only names.

Phase 4.5 adds the consulting hierarchy: firm (organization) > consultant > end client >
engagement. A consultant reaches only engagements granted to them; a grant is revocable,
ends when the engagement finishes and every grant, revocation and view is in the audit log.
Disclosure incidents (an access error that exposed a report) are recorded here too.

Passwords are stored as salted scrypt hashes, never as text. Two-step sign-in uses
standard six-digit time-based codes (TOTP, RFC 6238), the kind authenticator apps show.
"""

import base64
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import struct
import time
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone

VERSION = 3  # 2: adds the organization-scoped analyst role (Phase 4); 3: consultants and engagements (Phase 4.5)
ROLES = ("admin", "employee", "analyst", "consultant")
RESPONSIBILITIES = ("ceo", "coo", "cco", "cfo")
DEFAULT_RESPONSIBILITIES = {"admin": ("ceo", "coo", "cco", "cfo"), "consultant": ("coo",), "analyst": ("cco",), "employee": ()}
INCIDENT_EVENTS = ("contained", "client_informed", "closed")
MAX_FAILURES = 5
LOCK_MINUTES = 15
STEP_SECONDS = 30
COMMON = {"password1234", "123456789012", "qwertyuiopas", "letmein12345", "throughline1", "admin1234567",
          "passwordpassword", "welcome12345", "iloveyou1234", "abc123abc123"}
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE organizations (
    id TEXT PRIMARY KEY CHECK (id GLOB '[A-Z0-9]*' AND length(id) BETWEEN 2 AND 40),
    name TEXT NOT NULL UNIQUE CHECK (length(name) BETWEEN 2 AND 120),
    operator INTEGER NOT NULL CHECK (operator IN (0, 1)),
    firm TEXT UNIQUE,
    data_folder TEXT,
    created_at TEXT NOT NULL,
    CHECK ((operator = 1 AND firm IS NULL AND data_folder IS NULL) OR (operator = 0 AND firm IS NOT NULL))
);
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations(id),
    username TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (username GLOB '[a-z0-9]*' AND length(username) BETWEEN 3 AND 40),
    display_name TEXT NOT NULL CHECK (length(display_name) BETWEEN 1 AND 80),
    role TEXT NOT NULL CHECK (role IN ('admin', 'employee', 'analyst', 'consultant')),
    password_hash TEXT NOT NULL,
    must_change INTEGER NOT NULL DEFAULT 1,
    totp_secret TEXT,
    totp_enabled INTEGER NOT NULL DEFAULT 0,
    totp_last_step INTEGER,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    disabled INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    UNIQUE (id, org_id)
);
-- The composite key makes the database itself refuse an assignment filed under another organization.
CREATE TABLE assignments (
    user_id TEXT NOT NULL,
    org_id TEXT NOT NULL,
    scope TEXT NOT NULL,
    PRIMARY KEY (user_id, scope),
    FOREIGN KEY (user_id, org_id) REFERENCES users (id, org_id) ON DELETE CASCADE
);
CREATE TRIGGER assignments_for_client_employees BEFORE INSERT ON assignments
WHEN (SELECT role FROM users WHERE id = NEW.user_id) <> 'employee'
  OR (SELECT operator FROM organizations WHERE id = NEW.org_id) <> 0
BEGIN SELECT RAISE(ABORT, 'assignments: client-organization employees only'); END;
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    actor TEXT,
    org_id TEXT,
    action TEXT NOT NULL,
    target TEXT,
    detail TEXT
);
CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_log BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
"""
# Phase 4.5: the consulting hierarchy. Each engagement is isolated as strictly as an organization: its own folder,
# found from this table and never from a request, and a consultant reaches it only through an open grant.
ENGAGEMENTS = """
CREATE TABLE clients (
    org_id TEXT NOT NULL REFERENCES organizations(id),
    id TEXT NOT NULL CHECK (id GLOB 'CL-[0-9]*'),
    name TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 120),
    created_at TEXT NOT NULL,
    PRIMARY KEY (org_id, id)
);
CREATE TABLE engagements (
    id TEXT PRIMARY KEY CHECK (id GLOB 'ENG-[0-9]*'),
    org_id TEXT NOT NULL,
    client_id TEXT NOT NULL,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 2 AND 120),
    mapping TEXT NOT NULL,
    method TEXT NOT NULL,
    folder TEXT NOT NULL CHECK (folder GLOB 'ENG-[0-9]*'),
    status TEXT NOT NULL CHECK (status IN ('active', 'finished')),
    created_at TEXT NOT NULL,
    finished_at TEXT,
    UNIQUE (id, org_id),
    UNIQUE (org_id, folder),
    FOREIGN KEY (org_id, client_id) REFERENCES clients (org_id, id)
);
CREATE TRIGGER engagements_only_finish BEFORE UPDATE ON engagements
WHEN NOT (OLD.status = 'active' AND NEW.status = 'finished' AND NEW.id = OLD.id AND NEW.org_id = OLD.org_id
          AND NEW.client_id = OLD.client_id AND NEW.mapping = OLD.mapping AND NEW.method = OLD.method
          AND NEW.folder = OLD.folder AND NEW.title = OLD.title AND NEW.finished_at IS NOT NULL)
BEGIN SELECT RAISE(ABORT, 'an engagement can only move from active to finished'); END;
CREATE TRIGGER engagements_stay BEFORE DELETE ON engagements BEGIN SELECT RAISE(ABORT, 'engagements are kept'); END;
CREATE TRIGGER clients_keep BEFORE UPDATE ON clients BEGIN SELECT RAISE(ABORT, 'clients are kept as recorded'); END;
CREATE TRIGGER clients_stay BEFORE DELETE ON clients BEGIN SELECT RAISE(ABORT, 'clients are kept'); END;
-- Grants and revocations are separate rows, never edited, so access history cannot be rewritten.
CREATE TABLE engagement_access (
    id INTEGER PRIMARY KEY,
    engagement_id TEXT NOT NULL,
    org_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK (action IN ('grant', 'revoke')),
    actor TEXT,
    at TEXT NOT NULL,
    reason TEXT,
    FOREIGN KEY (engagement_id, org_id) REFERENCES engagements (id, org_id),
    FOREIGN KEY (user_id, org_id) REFERENCES users (id, org_id)
);
CREATE TRIGGER engagement_access_consultants BEFORE INSERT ON engagement_access
WHEN NEW.action = 'grant' AND ((SELECT role FROM users WHERE id = NEW.user_id) <> 'consultant'
                               OR (SELECT status FROM engagements WHERE id = NEW.engagement_id) <> 'active')
BEGIN SELECT RAISE(ABORT, 'engagement access: consultants on active engagements only'); END;
CREATE TRIGGER engagement_access_keep BEFORE UPDATE ON engagement_access BEGIN SELECT RAISE(ABORT, 'access history is append-only'); END;
CREATE TRIGGER engagement_access_stay BEFORE DELETE ON engagement_access BEGIN SELECT RAISE(ABORT, 'access history is append-only'); END;
-- A disclosure incident: someone saw a report they should not have. Opened, contained, client informed (a person
-- records this; nothing is sent), closed. What was exposed to whom is copied from the audit log when it is opened.
CREATE TABLE incidents (
    id TEXT PRIMARY KEY CHECK (id GLOB 'INC-[0-9]*'),
    org_id TEXT NOT NULL REFERENCES organizations(id),
    engagement_id TEXT,
    report_id TEXT,
    version INTEGER,
    correction_id TEXT,
    summary TEXT NOT NULL CHECK (length(summary) BETWEEN 5 AND 1000),
    exposure TEXT NOT NULL,
    opened_by TEXT NOT NULL,
    opened_at TEXT NOT NULL
);
CREATE TABLE incident_events (
    id INTEGER PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(id),
    event TEXT NOT NULL CHECK (event IN ('contained', 'client_informed', 'closed')),
    note TEXT NOT NULL CHECK (length(note) BETWEEN 1 AND 1000),
    actor TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE TRIGGER incidents_keep BEFORE UPDATE ON incidents BEGIN SELECT RAISE(ABORT, 'incident records are append-only'); END;
CREATE TRIGGER incidents_stay BEFORE DELETE ON incidents BEGIN SELECT RAISE(ABORT, 'incident records are append-only'); END;
CREATE TRIGGER incident_events_keep BEFORE UPDATE ON incident_events BEGIN SELECT RAISE(ABORT, 'incident records are append-only'); END;
CREATE TRIGGER incident_events_stay BEFORE DELETE ON incident_events BEGIN SELECT RAISE(ABORT, 'incident records are append-only'); END;
"""
RESPONSIBILITIES_SCHEMA = """
CREATE TABLE IF NOT EXISTS user_responsibilities (
    user_id TEXT NOT NULL,
    org_id TEXT NOT NULL,
    responsibility TEXT NOT NULL CHECK (responsibility IN ('ceo', 'coo', 'cco', 'cfo')),
    PRIMARY KEY (user_id, responsibility),
    FOREIGN KEY (user_id, org_id) REFERENCES users (id, org_id) ON DELETE CASCADE
);
"""


class AccountError(Exception):
    """A refused account action, with the HTTP status the server should return."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def now_utc():
    return datetime.now(timezone.utc)


def _iso(moment):
    return moment.isoformat(timespec="seconds")


# ---- passwords -----------------------------------------------------------------
def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def check_password(password, stored):
    try:
        kind, n, r, p, salt, digest = stored.split("$")
        if kind != "scrypt":
            return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt),
                                n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(actual, base64.b64decode(digest))
    except (ValueError, TypeError):
        return False


if not hasattr(hashlib, "scrypt"):
    raise ValueError("the workspace needs Python with hashlib.scrypt; see docs/running-on-different-machines.md")
DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


def password_problem(password, username=""):
    """Return why a new password is refused, or None."""
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return "use 12 to 128 characters"
    if password.lower() in COMMON or len(set(password)) < 5:
        return "choose a less common password"
    if username and username.lower() in password.lower():
        return "do not include your username"
    return None


def temporary_password():
    return secrets.token_urlsafe(12)


# ---- two-step codes --------------------------------------------------------------
def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp(secret, step):
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{value % 1_000_000:06d}"


def current_step(clock=time.time):
    return int(clock() // STEP_SECONDS)


class Store:
    def __init__(self, path, clock=time.time):
        self.path = path
        self.clock = clock
        if path.is_symlink():
            raise ValueError("expected a local accounts database file")
        if path.is_file():
            with closing(sqlite3.connect(path, timeout=10)) as probe:
                found = probe.execute("PRAGMA user_version").fetchone()[0]
            if found == 1:
                self._migrate_to_2()
                found = 2
            if found == 2:
                self._migrate_to_3()
        with self._db() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                db.executescript(SCHEMA + ENGAGEMENTS + RESPONSIBILITIES_SCHEMA)
                db.execute(f"PRAGMA user_version = {VERSION}")
                self.path.chmod(0o600)
            elif db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
                raise ValueError("unexpected accounts database version")
            else:
                db.executescript(RESPONSIBILITIES_SCHEMA)

    def _migrate_to_2(self):
        """Allow the analyst role (Phase 4)."""
        self._rebuild_users(1, 2, "CHECK (role IN ('admin', 'employee'))",
                            "CHECK (role IN ('admin', 'employee', 'analyst'))")

    def _migrate_to_3(self):
        """Allow the consultant role and add clients, engagements, grants and incidents (Phase 4.5)."""
        self._rebuild_users(2, 3, "CHECK (role IN ('admin', 'employee', 'analyst'))",
                            "CHECK (role IN ('admin', 'employee', 'analyst', 'consultant'))", ENGAGEMENTS)

    def _rebuild_users(self, start, end, old, new, extra=""):
        """SQLite cannot change a CHECK constraint, so the users table is rebuilt with every row, key and trigger
        intact (SQLite's documented 12-step procedure), all in one transaction. Nothing changes if any step fails."""
        with closing(sqlite3.connect(self.path, timeout=10, isolation_level=None)) as db:
            db.execute("PRAGMA foreign_keys = OFF")  # must be off so dropping the old table cascades nothing
            db.execute("BEGIN IMMEDIATE")
            try:
                if db.execute("PRAGMA user_version").fetchone()[0] != start:
                    db.execute("ROLLBACK")
                    return
                sql = db.execute("SELECT sql FROM sqlite_master WHERE name='users'").fetchone()[0]
                if old not in sql:
                    raise ValueError("unexpected accounts database layout; restore from a verified backup")
                triggers = [r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE type='trigger'")]
                # An earlier rebuild leaves the name quoted (CREATE TABLE "users"), so match either form.
                renamed, count = re.subn(r'^CREATE TABLE "?users"?(?=\s*\()', "CREATE TABLE users_next", sql.replace(old, new), count=1)
                if count != 1:
                    raise ValueError("unexpected accounts database layout; restore from a verified backup")
                db.execute(renamed)
                db.execute("INSERT INTO users_next SELECT * FROM users")
                for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
                    db.execute(f'DROP TRIGGER "{name}"')
                db.execute("DROP TABLE users")
                db.execute("ALTER TABLE users_next RENAME TO users")
                for trigger in triggers:
                    db.execute(trigger)
                for statement in _statements(extra):
                    db.execute(statement)
                if db.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("accounts migration found a broken reference; nothing was changed")
                db.execute(f"PRAGMA user_version = {end}")
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise

    @contextmanager
    def _db(self):
        if self.path.is_symlink():
            raise ValueError("expected a local accounts database file")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db

    def _now(self):
        return datetime.fromtimestamp(self.clock(), timezone.utc)

    def _audit(self, db, actor, org_id, action, target=None, detail=None):
        db.execute("INSERT INTO audit_log (at, actor, org_id, action, target, detail) VALUES (?, ?, ?, ?, ?, ?)",
                   (_iso(self._now()), actor, org_id, action, target,
                    json.dumps(detail, sort_keys=True) if detail is not None else None))

    def empty(self):
        with self._db() as db:
            return not db.execute("SELECT 1 FROM organizations").fetchone()

    # ---- reading ---------------------------------------------------------------
    @staticmethod
    def _revision(db, user_id):
        """The latest security event invalidates even sessions held by another local server."""
        return db.execute("""SELECT coalesce(max(id), 0) FROM audit_log WHERE target=?
                             AND action IN ('password_changed','two_step_on','two_step_off','sign_in_reset','disabled')""",
                          (user_id,)).fetchone()[0]

    def user(self, user_id):
        with self._db() as db:
            db.execute("BEGIN")
            row = db.execute("""
                SELECT u.*, o.name AS org_name, o.operator, o.firm, o.data_folder
                FROM users u JOIN organizations o ON o.id = u.org_id WHERE u.id = ?
            """, (user_id,)).fetchone()
            if not row:
                return None
            scopes = [r[0] for r in db.execute(
                "SELECT scope FROM assignments WHERE user_id = ? AND org_id = ? ORDER BY scope", (user_id, row["org_id"]))]
            engagements = self._granted(db, user_id) if row["role"] == "consultant" else []
            stored_resp = [r[0] for r in db.execute(
                "SELECT responsibility FROM user_responsibilities WHERE user_id = ? AND org_id = ?", (user_id, row["org_id"]))]
            if row["operator"]:
                responsibilities = []
            elif stored_resp:
                responsibilities = [r for r in RESPONSIBILITIES if r in stored_resp]
            else:
                responsibilities = list(DEFAULT_RESPONSIBILITIES.get(row["role"], ()))
            revision = self._revision(db, user_id)
        return {
            "revision": revision,
            "id": row["id"], "username": row["username"], "name": row["display_name"], "role": row["role"],
            "org": row["org_id"], "scopes": scopes, "engagements": engagements, "responsibilities": responsibilities,
            "must_change": bool(row["must_change"]),
            "two_step": bool(row["totp_enabled"]), "disabled": bool(row["disabled"]),
            "organization": {"id": row["org_id"], "name": row["org_name"], "operator": bool(row["operator"]),
                             "firm": row["firm"], "data_folder": row["data_folder"]},
        }

    def members(self, org_id):
        with self._db() as db:
            users = list(db.execute("SELECT id FROM users WHERE org_id = ? ORDER BY role, display_name", (org_id,)))
        return [self.user(row["id"]) for row in users]

    def organizations(self):
        with self._db() as db:
            return [dict(r) for r in db.execute("""
                SELECT o.id, o.name, o.operator, o.firm, o.data_folder IS NOT NULL AS has_data, o.created_at,
                       sum(u.role = 'admin') AS admins, sum(u.role = 'employee') AS employees
                FROM organizations o LEFT JOIN users u ON u.org_id = o.id
                GROUP BY o.id ORDER BY o.operator DESC, o.name
            """)]

    def audit_tail(self, org_id=None, limit=50):
        # Show usernames (or the organization's name) beside the stored ids, so admins can read the trail.
        query = """SELECT a.*, actor.username AS actor_name,
                          COALESCE(target.username, org.name) AS target_name
                   FROM audit_log a
                   LEFT JOIN users actor ON actor.id = a.actor
                   LEFT JOIN users target ON target.id = a.target
                   LEFT JOIN organizations org ON org.id = a.target"""
        with self._db() as db:
            if org_id:
                rows = db.execute(query + " WHERE a.org_id = ? ORDER BY a.id DESC LIMIT ?", (org_id, limit))
            else:
                rows = db.execute(query + " ORDER BY a.id DESC LIMIT ?", (limit,))
            return [dict(r) for r in rows]

    # ---- sign-in ---------------------------------------------------------------
    def authenticate(self, username, password, *, with_revision=False):
        """Return the user's id, or raise. The same message covers unknown names and wrong passwords."""
        username = str(username or "").strip().lower()
        refusal = None
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            if not row:
                check_password(str(password), DUMMY_HASH)  # take the same time as a real check
                refusal = AccountError(401, "incorrect username or password")
            elif row["locked_until"] and datetime.fromisoformat(row["locked_until"]) > self._now():
                refusal = AccountError(429, f"too many failed attempts; try again after {LOCK_MINUTES} minutes")
            elif not check_password(str(password), row["password_hash"]):
                failures = row["failed_attempts"] + 1
                locked = _iso(self._now() + timedelta(minutes=LOCK_MINUTES)) if failures >= MAX_FAILURES else None
                db.execute("UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                           (0 if locked else failures, locked, row["id"]))
                self._audit(db, None, row["org_id"], "sign_in_failed", row["id"], {"locked": bool(locked)})
                refusal = AccountError(401, "incorrect username or password")
            elif row["disabled"]:
                refusal = AccountError(403, "this account is disabled; ask your organization's admin")
            else:
                revision = self._revision(db, row["id"])
                db.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (row["id"],))
        # Raise only after the transaction commits, so a failed attempt is still counted.
        if refusal:
            raise refusal
        result = row["id"], bool(row["totp_enabled"])
        return (*result, revision) if with_revision else result

    def record_sign_in(self, user_id):
        with self._db() as db:
            org = db.execute("SELECT org_id FROM users WHERE id = ?", (user_id,)).fetchone()[0]
            self._audit(db, user_id, org, "signed_in", user_id)

    def verify_code(self, user_id, code, pending=False):
        """Accept the code for this 30-second step or the one either side, each only once."""
        code = str(code or "").strip()
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            secret = row["totp_secret"] if row else None
            if not secret or row["disabled"] or bool(row["totp_enabled"]) == pending or not re.fullmatch(r"[0-9]{6}", code):
                raise AccountError(401, "incorrect code")
            now = current_step(self.clock)
            last = row["totp_last_step"] or -1
            for step in (now - 1, now, now + 1):
                if step > last and hmac.compare_digest(totp(secret, step), code):
                    db.execute("UPDATE users SET totp_last_step = ? WHERE id = ?", (step, user_id))
                    if pending:
                        db.execute("UPDATE users SET totp_enabled = 1 WHERE id = ?", (user_id,))
                        self._audit(db, user_id, row["org_id"], "two_step_on", user_id)
                    return True
            self._audit(db, None, row["org_id"], "code_failed", user_id)
        raise AccountError(401, "incorrect or already used code")

    # ---- the user's own account -------------------------------------------------
    def change_password(self, user_id, current, new):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not check_password(str(current or ""), row["password_hash"]):
                raise AccountError(400, "current password is incorrect")
            problem = password_problem(new, row["username"])
            if problem:
                raise AccountError(400, f"new password refused: {problem}")
            if check_password(new, row["password_hash"]):
                raise AccountError(400, "new password refused: choose a different password")
            db.execute("UPDATE users SET password_hash = ?, must_change = 0 WHERE id = ?", (hash_password(new), user_id))
            self._audit(db, user_id, row["org_id"], "password_changed", user_id)

    def start_two_step(self, user_id):
        secret = new_secret()
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT username, totp_enabled FROM users WHERE id = ?", (user_id,)).fetchone()
            if row["totp_enabled"]:
                raise AccountError(409, "two-step sign-in is already on")
            db.execute("UPDATE users SET totp_secret = ?, totp_last_step = NULL WHERE id = ?", (secret, user_id))
        uri = f"otpauth://totp/ThroughLine%20(fictional):{row['username']}?secret={secret}&issuer=ThroughLine&digits=6&period=30"
        return {"secret": secret, "uri": uri}

    def confirm_two_step(self, user_id, code):
        self.verify_code(user_id, code, pending=True)

    def stop_two_step(self, user_id, password):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if not check_password(str(password or ""), row["password_hash"]):
                raise AccountError(400, "password is incorrect")
            db.execute("UPDATE users SET totp_enabled = 0, totp_secret = NULL, totp_last_step = NULL WHERE id = ?",
                       (user_id,))
            self._audit(db, user_id, row["org_id"], "two_step_off", user_id)

    # ---- admin actions (the server checks who may call each) ---------------------
    def _new_user(self, db, actor, org_id, username, name, role):
        username = str(username or "").strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,39}", username):
            raise AccountError(400, "username: 3 to 40 lowercase letters, digits, dots, dashes or underscores")
        name = str(name or "").strip()
        if not 1 <= len(name) <= 80:
            raise AccountError(400, "display name: 1 to 80 characters")
        password = temporary_password()
        user_id = "U-" + secrets.token_hex(5)
        try:
            db.execute("""INSERT INTO users (id, org_id, username, display_name, role, password_hash, must_change, created_at)
                          VALUES (?, ?, ?, ?, ?, ?, 1, ?)""",
                       (user_id, org_id, username, name, role, hash_password(password), _iso(self._now())))
        except sqlite3.IntegrityError:
            raise AccountError(409, "that username is already taken") from None
        self._audit(db, actor, org_id, "user_created", user_id, {"role": role, "username": username})
        return user_id, password

    def create_employee(self, actor, org_id, username, name, role="employee"):
        if role not in ("employee", "analyst", "consultant"):
            raise AccountError(400, "role must be employee, analyst or consultant")
        with self._db() as db:
            if role == "consultant" and not db.execute("SELECT 1 FROM engagements WHERE org_id = ?", (org_id,)).fetchone():
                raise AccountError(400, "only a consulting firm with engagements has consultants")
            user_id, password = self._new_user(db, actor, org_id, username, name, role)
        return {"user": self.user(user_id), "temporary_password": password}

    def create_organization(self, actor, org_id, name, firm, admin_username, admin_name):
        org_id = str(org_id or "").strip().upper()
        firm = str(firm or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{1,39}", org_id) or not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{1,39}", firm):
            raise AccountError(400, "organization and firm codes: 2 to 40 capital letters, digits or dashes")
        name = str(name or "").strip()
        if not 2 <= len(name) <= 120:
            raise AccountError(400, "organization name: 2 to 120 characters")
        with self._db() as db:
            try:
                db.execute("INSERT INTO organizations VALUES (?, ?, 0, ?, NULL, ?)", (org_id, name, firm, _iso(self._now())))
            except sqlite3.IntegrityError:
                raise AccountError(409, "that organization code, name or firm already exists") from None
            self._audit(db, actor, org_id, "organization_created", org_id, {"firm": firm})
            user_id, password = self._new_user(db, actor, org_id, admin_username, admin_name, "admin")
        return {"organization": org_id, "admin": self.user(user_id), "temporary_password": password}

    def set_assignments(self, actor, user_id, scopes):
        with self._db() as db:
            org = db.execute("SELECT org_id FROM users WHERE id = ?", (user_id,)).fetchone()[0]
            db.execute("DELETE FROM assignments WHERE user_id = ?", (user_id,))
            db.executemany("INSERT INTO assignments VALUES (?, ?, ?)", [(user_id, org, s) for s in scopes])
            self._audit(db, actor, org, "assignments_changed", user_id, {"scopes": scopes})
        return self.user(user_id)

    def set_responsibilities(self, actor, org_id, user_id, responsibilities):
        """Set one or more executive responsibilities (ceo, coo, cco, cfo) for a member in org_id."""
        if not isinstance(responsibilities, list) or not responsibilities:
            raise AccountError(400, "choose at least one responsibility: " + ", ".join(RESPONSIBILITIES))
        cleaned = []
        for r in responsibilities:
            code = str(r or "").strip().lower()
            if code not in RESPONSIBILITIES:
                raise AccountError(400, f"unknown responsibility '{r}'; choose from: {', '.join(RESPONSIBILITIES)}")
            if code not in cleaned:
                cleaned.append(code)
        ordered = [r for r in RESPONSIBILITIES if r in cleaned]
        with self._db() as db:
            row = db.execute("SELECT u.org_id, o.operator FROM users u JOIN organizations o ON o.id = u.org_id WHERE u.id = ?",
                             (user_id,)).fetchone()
            if not row or row["org_id"] != org_id:
                raise AccountError(404, "no such member in your organization")
            if row["operator"]:
                raise AccountError(400, "operator accounts do not hold client responsibilities")
            db.execute("DELETE FROM user_responsibilities WHERE user_id = ? AND org_id = ?", (user_id, org_id))
            db.executemany("INSERT INTO user_responsibilities VALUES (?, ?, ?)",
                           [(user_id, org_id, code) for code in ordered])
            self._audit(db, actor, org_id, "responsibilities_changed", user_id, {"responsibilities": ordered})
        return self.user(user_id)

    def reset_sign_in(self, actor, user_id):
        password = temporary_password()
        with self._db() as db:
            org = db.execute("SELECT org_id FROM users WHERE id = ?", (user_id,)).fetchone()[0]
            db.execute("""UPDATE users SET password_hash = ?, must_change = 1, totp_enabled = 0, totp_secret = NULL,
                          totp_last_step = NULL, failed_attempts = 0, locked_until = NULL WHERE id = ?""",
                       (hash_password(password), user_id))
            self._audit(db, actor, org, "sign_in_reset", user_id)
        return {"user": self.user(user_id), "temporary_password": password}

    def set_disabled(self, actor, user_id, disabled):
        with self._db() as db:
            org = db.execute("SELECT org_id FROM users WHERE id = ?", (user_id,)).fetchone()[0]
            db.execute("UPDATE users SET disabled = ? WHERE id = ?", (int(bool(disabled)), user_id))
            self._audit(db, actor, org, "disabled" if disabled else "enabled", user_id)
        return self.user(user_id)

    # ---- practice data -----------------------------------------------------------
    def seed(self, directory, data_folders, must_change=True):
        """Load the fictional organizations once. Returns [(org, username, role, temporary password)]."""
        if not self.empty():
            raise ValueError("accounts database already has organizations; nothing seeded")
        with self._db() as db:
            logins = self._load_orgs(db, directory["organizations"], data_folders, must_change)
            self._audit(db, None, None, "seeded_practice_accounts", None, {"organizations": len(directory["organizations"])})
        return logins

    def seed_missing(self, directory, data_folders, must_change=True):
        """Add organizations listed in the directory that this database lacks; never touch existing ones.
        Returns the new practice logins, which the caller writes to a private file and never prints."""
        with self._db() as db:
            have = {r[0] for r in db.execute("SELECT id FROM organizations")}
            new = [o for o in directory["organizations"] if o["id"] not in have]
            logins = self._load_orgs(db, new, data_folders, must_change)
            if new:
                self._audit(db, None, None, "added_practice_organizations", None, {"organizations": [o["id"] for o in new]})
        return logins

    def _load_orgs(self, db, organizations, data_folders, must_change):
        logins = []
        for org in organizations:
            operator = bool(org.get("operator"))
            db.execute("INSERT INTO organizations VALUES (?, ?, ?, ?, ?, ?)", (
                org["id"], org["name"], int(operator), org.get("firm"),
                None if operator else data_folders.get(org.get("firm")), _iso(self._now())))
            for member in org["members"]:
                password = temporary_password()
                db.execute("""INSERT INTO users (id, org_id, username, display_name, role, password_hash, must_change, created_at)
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                           (member["id"], org["id"], member["username"], member["name"], member["role"],
                            hash_password(password), int(must_change), _iso(self._now())))
                db.executemany("INSERT INTO assignments VALUES (?, ?, ?)",
                               [(member["id"], org["id"], s) for s in member["scopes"]])
                if not operator and member.get("responsibilities"):
                    db.executemany("INSERT INTO user_responsibilities VALUES (?, ?, ?)",
                                   [(member["id"], org["id"], r) for r in member["responsibilities"] if r in RESPONSIBILITIES])
                logins.append((org["name"], member["username"], member["role"], password))
            for client in org.get("clients", []):
                db.execute("INSERT INTO clients VALUES (?, ?, ?, ?)", (org["id"], client["id"], client["name"], _iso(self._now())))
            for eng in org.get("engagements", []):
                db.execute("INSERT INTO engagements (id, org_id, client_id, title, mapping, method, folder, status, created_at) "
                           "VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?)",
                           (eng["id"], org["id"], eng["client"], eng["title"], eng["mapping"], eng["method"], eng["folder"],
                            _iso(self._now())))
                self._audit(db, None, org["id"], "engagement_created", eng["id"], {"client": eng["client"]})
            for member in org["members"]:
                for eid in member.get("engagements", []):
                    self._grant(db, None, org["id"], eid, member["id"], "practice setup")
        return logins

    # ---- engagements (Phase 4.5); the server checks who may call each ---------------
    @staticmethod
    def _granted(db, user_id):
        """Engagements a consultant holds an open grant on: the latest row per engagement is a grant."""
        return [r[0] for r in db.execute("""
            SELECT a.engagement_id FROM engagement_access a JOIN engagements e ON e.id = a.engagement_id
            WHERE a.user_id = ? AND e.status = 'active' AND a.id = (
                SELECT max(b.id) FROM engagement_access b WHERE b.user_id = a.user_id AND b.engagement_id = a.engagement_id)
              AND a.action = 'grant' ORDER BY a.engagement_id""", (user_id,))]

    def _grant(self, db, actor, org_id, eid, user_id, reason):
        if eid in self._granted(db, user_id):
            raise AccountError(409, "this consultant already has access to the engagement")
        try:
            db.execute("INSERT INTO engagement_access (engagement_id, org_id, user_id, action, actor, at, reason) "
                       "VALUES (?, ?, ?, 'grant', ?, ?, ?)", (eid, org_id, user_id, actor, _iso(self._now()), reason))
        except sqlite3.IntegrityError as exc:
            raise AccountError(400, "access is granted only to a consultant of this firm on an active engagement "
                                    f"({exc})") from None
        self._audit(db, actor, org_id, "engagement_access_granted", user_id, {"engagement": eid, "reason": reason})

    def _revoke(self, db, actor, org_id, eid, user_id, reason):
        if eid not in self._granted(db, user_id):
            raise AccountError(409, "this consultant has no access to the engagement")
        db.execute("INSERT INTO engagement_access (engagement_id, org_id, user_id, action, actor, at, reason) "
                   "VALUES (?, ?, ?, 'revoke', ?, ?, ?)", (eid, org_id, user_id, actor, _iso(self._now()), reason))
        self._audit(db, actor, org_id, "engagement_access_revoked", user_id, {"engagement": eid, "reason": reason})

    @staticmethod
    def _reason(reason):
        reason = str(reason or "").strip()
        if not 3 <= len(reason) <= 300:
            raise AccountError(400, "give a reason of 3 to 300 characters")
        return reason

    def engagement(self, org_id, eid):
        with self._db() as db:
            row = db.execute("""SELECT e.*, c.name AS client_name FROM engagements e
                                JOIN clients c ON c.org_id = e.org_id AND c.id = e.client_id
                                WHERE e.id = ? AND e.org_id = ?""", (str(eid or ""), org_id)).fetchone()
            if not row:
                return None
            consultants = [dict(r) for r in db.execute(
                "SELECT id, username, display_name AS name FROM users WHERE org_id = ? AND role = 'consultant' ORDER BY username",
                (org_id,))]
            for c in consultants:
                c["access"] = row["id"] in self._granted(db, c["id"])
            trail = [dict(r) for r in db.execute("""
                SELECT a.action, a.at, a.reason, u.username AS consultant, actor.username AS by
                FROM engagement_access a JOIN users u ON u.id = a.user_id LEFT JOIN users actor ON actor.id = a.actor
                WHERE a.engagement_id = ? ORDER BY a.id""", (row["id"],))]
        return {**dict(row), "consultants": consultants, "access_history": trail}

    def engagements(self, org_id):
        with self._db() as db:
            ids = [r[0] for r in db.execute("SELECT id FROM engagements WHERE org_id = ? ORDER BY id", (org_id,))]
        return [self.engagement(org_id, i) for i in ids]

    def clients(self, org_id):
        with self._db() as db:
            return [dict(r) for r in db.execute("SELECT id, name FROM clients WHERE org_id = ? ORDER BY id", (org_id,))]

    def grant(self, actor, org_id, eid, user_id, reason):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            self._grant(db, actor, org_id, eid, user_id, self._reason(reason))
        return self.engagement(org_id, eid)

    def revoke(self, actor, org_id, eid, user_id, reason):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            self._revoke(db, actor, org_id, eid, user_id, self._reason(reason))
        return self.engagement(org_id, eid)

    def finish(self, actor, org_id, eid, reason):
        """Finish an engagement: every consultant's access ends; the firm keeps the approved results (Q9)."""
        reason = self._reason(reason)
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM engagements WHERE id = ? AND org_id = ?", (eid, org_id)).fetchone()
            if not row:
                raise AccountError(404, "no such engagement in your firm")
            if row["status"] != "active":
                raise AccountError(409, "this engagement is already finished")
            for (user_id,) in db.execute("SELECT id FROM users WHERE org_id = ? AND role = 'consultant'", (org_id,)).fetchall():
                if eid in self._granted(db, user_id):
                    self._revoke(db, actor, org_id, eid, user_id, "engagement finished")
            db.execute("UPDATE engagements SET status = 'finished', finished_at = ? WHERE id = ?", (_iso(self._now()), eid))
            self._audit(db, actor, org_id, "engagement_finished", eid, {"reason": reason})
        return self.engagement(org_id, eid)

    def record_view(self, actor, org_id, what, target, detail=None):
        """Every engagement or report view is in the audit log, so a disclosure incident can say who saw what."""
        with self._db() as db:
            self._audit(db, actor, org_id, what, target, detail)

    def views(self, org_id, report_id, version=None):
        """Who opened a report (or one version of it), from the audit log."""
        with self._db() as db:
            rows = db.execute("""SELECT a.at, a.actor, u.username, u.role, u.org_id AS viewer_org, a.detail
                                 FROM audit_log a LEFT JOIN users u ON u.id = a.actor
                                 WHERE a.action = 'report_viewed' AND a.target = ? ORDER BY a.id""", (report_id,))
            out = []
            for r in rows:
                detail = json.loads(r["detail"] or "{}")
                if version is not None and detail.get("version") != version:
                    continue
                out.append({"at": r["at"], "user": r["actor"], "username": r["username"], "role": r["role"],
                            "organization": r["viewer_org"], "version": detail.get("version"),
                            "engagement": detail.get("engagement"), "authorized_now": None})
            return out

    # ---- disclosure incidents (Phase 4.5 correction policy) -------------------------
    def open_incident(self, actor, org_id, summary, exposure, engagement=None, report=None, version=None, correction=None):
        summary = str(summary or "").strip()
        if not 5 <= len(summary) <= 1000:
            raise AccountError(400, "describe the access error in 5 to 1,000 characters")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            n = db.execute("SELECT count(*) FROM incidents").fetchone()[0] + 1
            iid = f"INC-{n:04d}"
            db.execute("INSERT INTO incidents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (iid, org_id, engagement, report, version, correction, summary,
                        json.dumps(exposure, sort_keys=True), actor, _iso(self._now())))
            self._audit(db, actor, org_id, "incident_opened", iid, {"report": report, "version": version,
                                                                   "exposed": len(exposure)})
        return self.incident(org_id, iid)

    def incident_event(self, actor, org_id, iid, event, note):
        if event not in INCIDENT_EVENTS:
            raise AccountError(400, f"event must be one of {', '.join(INCIDENT_EVENTS)}")
        note = str(note or "").strip()
        if not 1 <= len(note) <= 1000:
            raise AccountError(400, "add a note of 1 to 1,000 characters")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM incidents WHERE id = ? AND org_id = ?", (iid, org_id)).fetchone():
                raise AccountError(404, "no such incident in your organization")
            done = {r[0] for r in db.execute("SELECT event FROM incident_events WHERE incident_id = ?", (iid,))}
            if "closed" in done:
                raise AccountError(409, "this incident is closed")
            if event in done:
                raise AccountError(409, f"'{event.replace('_', ' ')}' is already recorded")
            if event == "closed" and not {"contained", "client_informed"} <= done:
                raise AccountError(409, "an incident closes only after it is contained and the client has been informed")
            db.execute("INSERT INTO incident_events (incident_id, event, note, actor, at) VALUES (?, ?, ?, ?, ?)",
                       (iid, event, note, actor, _iso(self._now())))
            self._audit(db, actor, org_id, f"incident_{event}", iid)
        return self.incident(org_id, iid)

    def incident(self, org_id, iid):
        with self._db() as db:
            row = db.execute("SELECT * FROM incidents WHERE id = ? AND org_id = ?", (iid, org_id)).fetchone()
            if not row:
                return None
            events = [dict(r) for r in db.execute("""SELECT e.event, e.note, e.at, u.username AS by FROM incident_events e
                                                     LEFT JOIN users u ON u.id = e.actor WHERE incident_id = ? ORDER BY e.id""", (iid,))]
        done = {e["event"] for e in events}
        status = ("closed" if "closed" in done else "client informed" if "client_informed" in done
                  else "contained, client not yet informed" if "contained" in done else "open, client not yet informed")
        # Founder rule (December 21, 2026): the client is told the same day the incident is opened, by this computer's date.
        def day(stamp):
            return datetime.fromisoformat(stamp).astimezone().date()
        told = next((day(e["at"]) for e in events if e["event"] == "client_informed"), None)
        inform_by = day(row["opened_at"])
        return {**dict(row), "exposure": json.loads(row["exposure"]), "events": events, "status": status,
                "client_informed": told is not None, "inform_by": inform_by.isoformat(),
                "late": (told or self._now().astimezone().date()) > inform_by}

    def incidents(self, org_id):
        with self._db() as db:
            ids = [r[0] for r in db.execute("SELECT id FROM incidents WHERE org_id = ? ORDER BY id DESC", (org_id,))]
        return [self.incident(org_id, i) for i in ids]


def _statements(script):
    """Split a schema script into statements for use inside an open transaction (executescript would commit)."""
    out, buffer = [], ""
    for line in script.splitlines(keepends=True):
        if line.strip().startswith("--") or not line.strip():
            continue
        buffer += line
        if sqlite3.complete_statement(buffer):
            out.append(buffer.strip())
            buffer = ""
    if buffer.strip():
        raise ValueError("incomplete schema statement")
    return out
