"""Local server settings, read from session environment variables.

Set a variable for one terminal session, for example:

    export THROUGHLINE_PORT=8800

or copy `.env.example` to `.env` (ignored by Git). A variable already set in the
session wins over the same name in `.env`.
"""

import ipaddress
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import config_registry
from .database import ROOT


DEFAULT_DATA = ROOT / "build" / "throughline"
DEFAULT_DIRECTORY = ROOT / "synthetic" / "organizations.json"
# Loaded dynamically from version-controlled config/organizations/*.json manifests.
DATA_FOLDERS = config_registry.data_folders()
LOOPBACK_NAMES = {"localhost"}
DEFAULT_LOCAL_OLLAMA_URL = "http://127.0.0.1:11434"
NAMES = (
    "THROUGHLINE_HOST", "THROUGHLINE_PORT", "THROUGHLINE_DATA", "THROUGHLINE_DIRECTORY", "THROUGHLINE_ACCOUNTS",
    "THROUGHLINE_SESSION_MINUTES", "THROUGHLINE_AUTOTEST_MINUTES", "THROUGHLINE_REPORT_DIR",
    "THROUGHLINE_VERIFY_ON_START", "THROUGHLINE_LOCAL_OLLAMA_MODEL", "THROUGHLINE_LOCAL_OLLAMA_URL",
)


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8765
    data: Path = DEFAULT_DATA
    directory: Path = DEFAULT_DIRECTORY
    accounts: Path = DEFAULT_DATA / "accounts.sqlite"
    session_minutes: int = 60
    autotest_minutes: int = 0
    report_dir: Path = DEFAULT_DATA / "issues"
    verify_on_start: bool = True
    local_ollama_model: str = ""
    local_ollama_url: str = DEFAULT_LOCAL_OLLAMA_URL

    def public(self):
        """Settings shown to operator admins in the browser. None of them is a secret."""
        return {
            "host": self.host, "port": self.port, "data": str(self.data), "directory": str(self.directory),
            "accounts": str(self.accounts),
            "report_dir": str(self.report_dir), "session_minutes": self.session_minutes,
            "autotest_minutes": self.autotest_minutes, "verify_on_start": self.verify_on_start,
            "local_ollama_model": self.local_ollama_model, "local_ollama_url": self.local_ollama_url,
        }


def read_dotenv(path):
    """Parse KEY=VALUE lines. No shell expansion, no command execution."""
    values = {}
    if not path.is_file():
        return values
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or not key.isidentifier():
            raise ValueError(f"{path.name} line {number}: expected KEY=VALUE")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key] = value
    return values


def is_loopback(host):
    if host.lower() in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def _integer(name, value, low, high):
    try:
        number = int(value)
    except ValueError:
        raise ValueError(f"{name} must be a whole number") from None
    if not low <= number <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return number


def _path(value):
    path = Path(value).expanduser()
    return path if path.is_absolute() else ROOT / path


def load(environ=None, dotenv=ROOT / ".env"):
    env = dict(read_dotenv(dotenv))
    env.update({k: v for k, v in (os.environ if environ is None else environ).items() if k in NAMES})
    host = env.get("THROUGHLINE_HOST", "127.0.0.1").strip()
    if not is_loopback(host):
        # Deployment beyond this computer is a separate founder decision.
        raise ValueError("THROUGHLINE_HOST must be a loopback address such as 127.0.0.1 or localhost")
    port = _integer("THROUGHLINE_PORT", env.get("THROUGHLINE_PORT", "8765"), 0, 65535)
    if 0 < port < 1024:
        raise ValueError("THROUGHLINE_PORT must be 0 or at least 1024")
    session = _integer("THROUGHLINE_SESSION_MINUTES", env.get("THROUGHLINE_SESSION_MINUTES", "60"), 5, 720)
    minutes = _integer("THROUGHLINE_AUTOTEST_MINUTES", env.get("THROUGHLINE_AUTOTEST_MINUTES", "0"), 0, 10080)
    if 0 < minutes < 5:
        raise ValueError("THROUGHLINE_AUTOTEST_MINUTES must be 0 (off) or at least 5")
    verify = env.get("THROUGHLINE_VERIFY_ON_START", "1").strip().lower()
    if verify not in {"0", "1", "true", "false", "yes", "no"}:
        raise ValueError("THROUGHLINE_VERIFY_ON_START must be 1 or 0")
    ollama_model = env.get("THROUGHLINE_LOCAL_OLLAMA_MODEL", "").strip()
    ollama_url = env.get("THROUGHLINE_LOCAL_OLLAMA_URL", DEFAULT_LOCAL_OLLAMA_URL).strip() or DEFAULT_LOCAL_OLLAMA_URL
    parsed_ollama = urlsplit(ollama_url)
    if parsed_ollama.scheme not in ("http", "https") or not is_loopback(parsed_ollama.hostname or ""):
        raise ValueError("THROUGHLINE_LOCAL_OLLAMA_URL must be a loopback address such as http://127.0.0.1:11434")
    data = _path(env["THROUGHLINE_DATA"]) if env.get("THROUGHLINE_DATA") else DEFAULT_DATA
    reports = _path(env["THROUGHLINE_REPORT_DIR"]) if env.get("THROUGHLINE_REPORT_DIR") else data / "issues"
    directory = _path(env["THROUGHLINE_DIRECTORY"]) if env.get("THROUGHLINE_DIRECTORY") else DEFAULT_DIRECTORY
    accounts = _path(env["THROUGHLINE_ACCOUNTS"]) if env.get("THROUGHLINE_ACCOUNTS") else data / "accounts.sqlite"
    return Settings(
        host, port, data, directory, accounts, session, minutes, reports, verify in {"1", "true", "yes"},
        ollama_model, ollama_url,
    )
