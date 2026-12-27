"""Automated verification for the Ask ThroughLine offline prototype and TL-CON-014 spec."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
PROTO = ROOT / "docs" / "prototypes" / "ask-throughline.html"
GUIDE = ROOT / "docs" / "prototypes" / "ask-throughline-guide.md"
SPEC = ROOT / "agents" / "advisory" / "throughline-assistant.md"
REGISTRY = ROOT / "agents" / "registry.json"


class TestAskThroughLine(unittest.TestCase):
    def test_live_offline_interactions(self):
        chrome = shutil.which("chromium") or shutil.which("google-chrome") or (
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        if not Path(chrome).is_file():
            self.skipTest("Open Demo checks manually; local Chromium unavailable")
        with tempfile.TemporaryDirectory() as profile:
            page = subprocess.run([
                chrome, "--headless", "--disable-background-networking", "--disable-sync",
                "--no-first-run", "--no-default-browser-check", "--host-resolver-rules=MAP * ~NOTFOUND",
                "--user-data-dir=" + profile, "--dump-dom", PROTO.as_uri() + "?checks"
            ], capture_output=True, text=True, timeout=45, check=True).stdout
        self.assertIn("Quarterly export isolates", page)
        self.assertIn("Changed, incomplete or unreviewed evidence blocks printing", page)
        self.assertRegex(page, r'<h1 class="gap">\d+ passed · 0 failed</h1>', page[-2300:])

    def test_only_ask_throughline_prototype_remains(self):
        self.assertTrue(PROTO.exists())
        self.assertTrue(GUIDE.exists())
        self.assertFalse((ROOT / "docs" / "prototypes" / "risk-governance-demo.html").exists())
        self.assertFalse((ROOT / "docs" / "prototypes" / "privacy-and-policies.html").exists())

    def test_prototype_is_offline_and_csp_hardened(self):
        html = PROTO.read_text(encoding="utf-8")
        self.assertIn("default-src 'none'", html)
        self.assertIsNone(re.search(r"https?://", html))
        self.assertIn("Ask ThroughLine", html)
        self.assertIn("ThroughLine Analyst", html)
        self.assertIn("border-radius: 999px", html)

    def test_spec_and_registry_alignment(self):
        spec_text = SPEC.read_text(encoding="utf-8")
        self.assertIn("Agent ID: TL-CON-014", spec_text)
        self.assertIn("Status: Proposed", spec_text)
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
        entries = [c for c in data["capabilities"] if c["id"] == "TL-CON-014"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["status"], "proposed")
        self.assertEqual(entries[0]["mcp"]["status"], "not exposed")


if __name__ == "__main__":
    unittest.main()
