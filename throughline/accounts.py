"""Saved organizations, users, property assignments and an audit trail.

The accounts database is a local SQLite file (default build/throughline/accounts.sqlite).
It survives a server restart. It never holds client records: property figures stay in
each organization's own data folder, which this module only names.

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

VERSION = 2  # 2: adds the organization-scoped analyst role (Phase 4)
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
    role TEXT NOT NULL CHECK (role IN ('admin', 'employee', 'analyst')),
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
                if probe.execute("PRAGMA user_version").fetchone()[0] == 1:
                    probe.close()
                    self._migrate_to_2()
        with self._db() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                db.executescript(SCHEMA)
                db.execute(f"PRAGMA user_version = {VERSION}")
                self.path.chmod(0o600)
            elif db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
                raise ValueError("unexpected accounts database version")

    def _migrate_to_2(self):
        """Allow the analyst role. SQLite cannot change a CHECK constraint, so the users table is rebuilt with
        every row, key and trigger intact (SQLite's documented 12-step procedure), all in one transaction."""
        with closing(sqlite3.connect(self.path, timeout=10, isolation_level=None)) as db:
            db.execute("PRAGMA foreign_keys = OFF")  # must be off so dropping the old table cascades nothing
            db.execute("BEGIN IMMEDIATE")
            try:
                if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                    db.execute("ROLLBACK")
                    return
                sql = db.execute("SELECT sql FROM sqlite_master WHERE name='users'").fetchone()[0]
                old = "CHECK (role IN ('admin', 'employee'))"
                if old not in sql:
                    raise ValueError("unexpected accounts database layout; restore from a verified backup")
                triggers = [r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE type='trigger'")]
                db.execute(sql.replace(old, "CHECK (role IN ('admin', 'employee', 'analyst'))")
                              .replace("CREATE TABLE users", "CREATE TABLE users_v2", 1))
                db.execute("INSERT INTO users_v2 SELECT * FROM users")
                for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
                    db.execute(f'DROP TRIGGER "{name}"')
                db.execute("DROP TABLE users")
                db.execute("ALTER TABLE users_v2 RENAME TO users")
                for trigger in triggers:
                    db.execute(trigger)
                if db.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("accounts migration found a broken reference; nothing was changed")
                db.execute("PRAGMA user_version = 2")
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
            revision = self._revision(db, user_id)
        return {
            "revision": revision,
            "id": row["id"], "username": row["username"], "name": row["display_name"], "role": row["role"],
            "org": row["org_id"], "scopes": scopes, "must_change": bool(row["must_change"]),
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
        if role not in ("employee", "analyst"):
            raise AccountError(400, "role must be employee or analyst")
        with self._db() as db:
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
        logins = []
        with self._db() as db:
            for org in directory["organizations"]:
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
                    logins.append((org["name"], member["username"], member["role"], password))
            self._audit(db, None, None, "seeded_practice_accounts", None, {"organizations": len(directory["organizations"])})
        return logins
