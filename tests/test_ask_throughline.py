"""Automated verification for the Ask ThroughLine offline prototype and TL-CON-014 spec."""

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
PROTO = ROOT / "docs" / "prototypes" / "ask-throughline.html"
GUIDE = ROOT / "docs" / "prototypes" / "ask-throughline-guide.md"
SPEC = ROOT / "agents" / "advisory" / "throughline-assistant.md"
REGISTRY = ROOT / "agents" / "registry.json"


class TestAskThroughLine(unittest.TestCase):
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
