"""Organizations, roles and practice sessions for the local server.

Users are organizations with admins and employees:

- An **employee** sees only the property scopes assigned to them.
- An organization **admin** sees every scope of their own organization and can
  change which of those scopes each employee sees (in memory, for this session).
- An **operator** organization (ThroughLine's own team) has no client data. Its
  admins see the auto-test issue reports and can start a run.

Every check here runs on the server. The browser only displays what it is sent.
Sign-in is a practice step with fictional users and no password: it is not
authentication and must not be used with real accounts or client data.
"""

import json
import secrets
import threading
import time
from copy import deepcopy

ROLES = ("admin", "employee")


class AccessError(Exception):
    """Raised with an HTTP status: 401 not signed in, 403 not allowed."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Directory:
    def __init__(self, data):
        self._lock = threading.Lock()
        self.orgs = {}
        self.users = {}
        for org in data["organizations"]:
            if org["id"] in self.orgs:
                raise ValueError(f"directory: duplicate organization {org['id']}")
            if bool(org.get("operator")) == bool(org.get("firm")):
                raise ValueError(f"directory: {org['id']} must be either an operator or a client firm")
            self.orgs[org["id"]] = {k: org[k] for k in ("id", "name", "firm")} | {"operator": bool(org.get("operator"))}
            for member in org["members"]:
                if member["id"] in self.users:
                    raise ValueError(f"directory: duplicate user {member['id']}")
                if member["role"] not in ROLES:
                    raise ValueError(f"directory: {member['id']} has unknown role {member['role']}")
                if member["role"] == "admin" and member["scopes"]:
                    raise ValueError(f"directory: admin {member['id']} gets scopes from the organization")
                if len(set(member["scopes"])) != len(member["scopes"]):
                    raise ValueError(f"directory: {member['id']} lists a scope twice")
                self.users[member["id"]] = dict(member, org=org["id"], scopes=list(member["scopes"]))

    @classmethod
    def load(cls, path):
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def public(self):
        """Who can be chosen on the practice sign-in screen."""
        with self._lock:
            return [dict(org, members=[{k: u[k] for k in ("id", "name", "role")}
                                       for u in self.users.values() if u["org"] == org["id"]])
                    for org in self.orgs.values()]

    def user(self, user_id):
        with self._lock:
            found = self.users.get(user_id)
            return deepcopy(found) if found else None

    def allowed(self, user, data_firm, data_scopes):
        """The scopes this user may read in a batch that belongs to data_firm."""
        org = self.orgs[user["org"]]
        if org["operator"] or org["firm"] != data_firm:
            return []  # Same scope code in another firm is a different property.
        if user["role"] == "admin":
            return list(data_scopes)
        return [s for s in data_scopes if s in user["scopes"]]

    def members(self, admin):
        with self._lock:
            return [deepcopy(u) for u in self.users.values() if u["org"] == admin["org"]]

    def assign(self, admin, user_id, scopes, data_firm, data_scopes):
        if admin["role"] != "admin" or self.orgs[admin["org"]]["operator"]:
            raise AccessError(403, "only a client organization's admin can assign properties")
        if self.orgs[admin["org"]]["firm"] != data_firm:
            raise AccessError(403, "this organization has no loaded properties to assign")
        if not isinstance(scopes, list) or not all(isinstance(s, str) for s in scopes):
            raise AccessError(400, "scopes must be a list of scope codes")
        unknown = sorted(set(scopes) - set(data_scopes))
        if unknown:
            raise AccessError(400, f"not a property of this organization: {', '.join(unknown)}")
        with self._lock:
            target = self.users.get(user_id)
            if not target or target["org"] != admin["org"]:
                raise AccessError(404, "no such member in your organization")
            if target["role"] != "employee":
                raise AccessError(400, "admins already see every property of their organization")
            target["scopes"] = [s for s in data_scopes if s in scopes]
            return deepcopy(target)


class Sessions:
    """Random session ids kept only in this server's memory; they end on restart or expiry."""

    def __init__(self, minutes, clock=time.monotonic):
        self.seconds = minutes * 60
        self.clock = clock
        self._lock = threading.Lock()
        self._items = {}

    def start(self, user_id):
        sid = secrets.token_urlsafe(32)
        with self._lock:
            now = self.clock()
            self._items = {k: v for k, v in self._items.items() if v[1] > now}
            self._items[sid] = (user_id, now + self.seconds)
        return sid

    def user_id(self, sid):
        if not sid:
            return None
        with self._lock:
            item = self._items.get(sid)
            if not item:
                return None
            if item[1] <= self.clock():
                del self._items[sid]
                return None
            return item[0]

    def end(self, sid):
        with self._lock:
            self._items.pop(sid, None)
