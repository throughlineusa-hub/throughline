"""Who may see which properties, and the short-lived sign-in records kept in memory.

Users are organizations with admins and employees:

- An **employee** sees only the property scopes assigned to them.
- An organization **admin** sees every scope of their own organization and manages
  their organization's employees.
- An **operator** organization (ThroughLine's own team) has no client data. Its admins
  see the auto-test issue reports and create organizations.

Organizations, users and assignments are saved in accounts.py. Each organization's
figures live in its own database file (see server.Workspace). Every check here runs
on the server; the browser only displays what it is sent.
"""

import secrets
import threading
import time


def allowed(user, data_firm, data_scopes):
    """The scopes this user may read in a batch that belongs to data_firm."""
    org = user["organization"]
    if org["operator"] or not data_firm or org["firm"] != data_firm:
        return []  # The same scope code in another firm is a different property.
    if user["role"] in ("admin", "analyst"):  # an analyst reviews the whole organization's reports, read-only
        return list(data_scopes)
    return [s for s in data_scopes if s in user["scopes"]]


class Sessions:
    """Random ids kept only in this server's memory; they end on sign-out, expiry or restart."""

    def __init__(self, minutes, clock=time.monotonic):
        self.seconds = minutes * 60
        self.clock = clock
        self._lock = threading.Lock()
        self._items = {}

    def start(self, user_id, seconds=None, *, revision=None):
        sid = secrets.token_urlsafe(32)
        with self._lock:
            now = self.clock()
            self._items = {k: v for k, v in self._items.items() if v[1] > now}
            self._items[sid] = (user_id, now + (seconds or self.seconds), revision, 0)
        return sid

    def revision(self, sid):
        with self._lock:
            return self._items[sid][2] if sid in self._items else None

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

    def end_user(self, user_id, keep=None):
        """Sign a user out everywhere, for example after a password reset or when disabled."""
        with self._lock:
            self._items = {k: v for k, v in self._items.items() if v[0] != user_id or k == keep}


class Challenges(Sessions):
    """A password was right and a two-step code is still due: five minutes, five tries."""

    TRIES = 5

    def __init__(self, clock=time.monotonic):
        super().__init__(5, clock)

    def attempt(self, token):
        with self._lock:
            item = self._items.get(token)
            if not item or item[1] <= self.clock() or item[3] >= self.TRIES:
                self._items.pop(token, None)
                return None
            self._items[token] = (*item[:3], item[3] + 1)
            return item[0]
