"""Phase 3.5: the capability registry checks and the read-only gateway contract (fake transport, no server)."""

import copy
import unittest

from throughline import capabilities


def problems_after(change):
    data = copy.deepcopy(capabilities.load())
    change(data)
    return capabilities.check(data)


def cap(data, cid):
    return next(c for c in data["capabilities"] if c["id"] == cid)


class RegistryTests(unittest.TestCase):
    def test_the_registry_matches_the_code_and_documents(self):
        self.assertEqual(capabilities.check(), [])
        self.assertEqual((capabilities.ROOT / "agents" / "agent-registry.md").read_text(encoding="utf-8"),
                         capabilities.render())

    def test_every_check_catches_a_deliberately_broken_registry(self):
        cases = {
            "duplicate identifier": lambda d: d["capabilities"].append(copy.deepcopy(cap(d, "TL-DATA-001"))),
            "missing instruction file": lambda d: cap(d, "TL-DATA-001").update(spec="agents/data/nothing.md"),
            "broken implementation reference": lambda d: cap(d, "TL-DATA-001")["implementation"].append("throughline/gone.py"),
            "missing dependency": lambda d: cap(d, "TL-DATA-001")["depends_on"].append("TL-DATA-999"),
            "circular dependency": lambda d: cap(d, "TL-DATA-002")["depends_on"].append("TL-DATA-001"),
            "unsupported interface version": lambda d: cap(d, "TL-ANL-002").update(interface_version="9"),
            "missing test file": lambda d: cap(d, "TL-ANL-002")["tests"].append("tests/test_gone.py"),
            "operator-only": lambda d: cap(d, "TL-OPS-002")["operations"][0]["roles"].append("employee"),
            "unregistered feature: route GET /api/alerts": lambda d: cap(d, "TL-ANL-003")["operations"].pop(0),
            "unregistered feature: throughline/backup.py": lambda d: cap(d, "TL-OPS-001")["implementation"].remove("throughline/backup.py"),
            "unregistered feature: command 'run'": lambda d: [o.update(entry="none") for o in cap(d, "TL-ORC-001")["operations"] if o["entry"] == "CLI run"],
            "proposed functionality is marked as built": lambda d: cap(d, "TL-CON-014")["implementation"].append("throughline/report.py"),
            "operational capability depends on proposed": lambda d: cap(d, "TL-ANL-001")["depends_on"].append("TL-CON-014"),
            "is a read but is classified": lambda d: cap(d, "TL-ANL-003")["operations"][0].update(kind="state_changing"),
            "out of date": lambda d: d.update(registry_version="changed"),
        }
        for expected, change in cases.items():
            with self.subTest(expected):
                found = problems_after(change)
                self.assertTrue(any(expected in p for p in found), found)

    def test_the_registry_grants_nothing(self):
        data = capabilities.load()
        self.assertIn("never grants runtime permission", data["note"])
        for c in data["capabilities"]:
            if c["status"] == "proposed":
                self.assertEqual(c["mcp"]["status"], "not exposed")
        for name, tool in capabilities.TOOLS.items():
            self.assertTrue(tool["route"] is None or tool["route"].startswith("GET "), name)


class FakeWorkspace:
    def __init__(self, answers=None, down=False):
        self.answers, self.down, self.calls = answers or {}, down, []

    def __call__(self, path):
        self.calls.append(path)
        if self.down:
            raise ConnectionRefusedError("workspace not running")
        return self.answers.get(path.split("?")[0], (404, {"error": "no such API route"}))


class GatewayContractTests(unittest.TestCase):
    def gateway(self, **kw):
        self.fake = FakeWorkspace(**kw)
        return capabilities.Gateway(self.fake)

    def test_discovery_lists_tools_and_capabilities_without_data(self):
        g = self.gateway()
        result = g.call(capabilities.request("list_capabilities"))
        self.assertEqual(result["status"], "successful")
        self.assertEqual(len(result["output"]["tools"]), len(capabilities.TOOLS))
        self.assertEqual(self.fake.calls, [])

    def test_valid_request_and_output_subset(self):
        g = self.gateway(answers={"/api/runs": (200, {"runs": [1], "time": {"processing_ms": 5}, "deliveries": [], "incoming": [], "stages": []})})
        result = g.call(capabilities.request("get_processing_metrics"))
        self.assertEqual((result["status"], sorted(result["output"])), ("successful", ["stages", "time"]))

    def test_refusals(self):
        g = self.gateway()
        good = capabilities.request("list_alerts")
        cases = [
            (dict(good, tool="drop_tables"), "unsupported"),
            (dict(good, interface_version="2"), "unsupported"),
            (dict(good, role="org_admin"), "unauthorized"),
            (dict(good, params={"organization": "org2"}), "unauthorized"),
            (dict(good, params={"sql": "SELECT 1"}), "failed"),
            (dict(good, params={"scope": 7}), "failed"),
            (dict(good, request_id="x"), "failed"),
            (dict(good, chain=["TL-ORC-001", "TL-ANL-004", "TL-GOV-002"]), "unsupported"),
            (dict(good, chain=["TL-ANL-003"]), "unsupported"),
            ("not an object", "unsupported"),
        ]
        for req, status in cases:
            with self.subTest(req=req):
                self.assertEqual(g.call(req)["status"], status)
        self.assertEqual(self.fake.calls, [])
        self.assertTrue(all(set(e) == {"request_id", "correlation_id", "tool", "status"} for e in g.log))

    def test_server_answers_map_to_shared_statuses(self):
        for http, status in ((401, "unauthorized"), (403, "unauthorized"), (404, "unsupported"), (409, "held"),
                             (400, "failed"), (500, "failed")):
            g = self.gateway(answers={"/api/alerts": (http, {"error": "x"})})
            self.assertEqual(g.call(capabilities.request("list_alerts"))["status"], status)

    def test_unavailable_workspace_is_a_controlled_failure(self):
        result = self.gateway(down=True).call(capabilities.request("get_reporting_history"))
        self.assertEqual(result["status"], "failed")
        self.assertIn("nothing was changed", result["errors"][0])

    def test_duplicates_are_answered_once(self):
        g = self.gateway(answers={"/api/cutoffs": (200, {"cutoffs": ["2026-10-05"]})})
        req = capabilities.request("get_reporting_history")
        first, second = g.call(req), g.call(dict(req))
        self.assertEqual(len(self.fake.calls), 1)
        self.assertTrue(second["duplicate"])
        self.assertEqual(first["output"], second["output"])
        self.assertEqual(g.call(dict(req, tool="list_alerts"))["status"], "failed")


if __name__ == "__main__":
    unittest.main()
