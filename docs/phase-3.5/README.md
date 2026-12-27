# ThroughLine | Phase 3.5 continuous engineering and agent-ready architecture

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Testing checklist and permanent backlogs, fictional prototype · **Authority:** [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../../agent-rule.md)

**Decision this serves:** Can every ThroughLine feature be found, checked, connected and maintained as part of one system, ready for a future, separately approved MCP integration, without rebuilding business logic?

**New terms.** A **capability** is one bounded piece of ThroughLine's work, such as intake or monitoring. Its **agent specification** is the Markdown file that says what it may and may not do; it is not an AI and grants no permission. The **registry** is the one list of capabilities. **MCP** (Model Context Protocol) is a standard way for an AI application to discover and call tools; nothing here turns it on. A **gateway** is the single, checked door a future MCP adapter would use.

## What was built

| Requirement | Evidence |
|---|---|
| Phases are permanent lifecycles; no isolated features | [Decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [agent rule](../../agent-rule.md), [AGENTS.md section 12](../../AGENTS.md#12-keep-every-capability-connected-and-maintained) |
| Phase 1 and 2 lifecycle assessments and backlogs | [Phase 1](../phase-1/backlog.md), [Phase 2](../phase-2/backlog.md) |
| Every existing capability inventoried, with a permanent identifier and its own specification | 21 operational and 5 proposed in the [registry](../../agents/agent-registry.md); the check fails if any server route, Python module or command is unregistered |
| Agent standard, communication contract, lifecycle, MCP readiness | [agents/](../../agents/README.md) |
| Machine-readable registry with automated checks | [`agents/registry.json`](../../agents/registry.json), [`capabilities.py`](../../throughline/capabilities.py); runs in the documentation check, auto-test and release |
| Fictional MCP interface tests | [`tests/test_capabilities.py`](../../tests/test_capabilities.py) and the gateway tests in [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) |
| Cross-phase integration with broken dependencies | [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) |
| Phase 4 and 5 dependencies | Proposed TL-CON specifications; a test confirms each rests on verified history |
| A defect found by the cross-phase test, and fixed | Backups left out Phase 3 intake and run records; a restored workspace lost which deliveries were accepted. [`backup.py`](../../throughline/backup.py) now copies them |

## Check it yourself

- [ ] `python3 -m throughline capabilities check` prints `OK`. At the end of Phase 3.5 it listed 26 capabilities (21 operational, 5 proposed); [Phase 4](../phase-4/README.md) listed 27 (24 operational, 3 proposed), and [Phase 4.5](../phase-4.5/README.md) listed 37 (34 operational, 3 proposed). With the policy engine, proposed assistant and [offline board view](../../agents/analytics/board-view.md) it lists 40 (36 operational, 4 proposed).
- [ ] Open [agent-registry.md](../../agents/agent-registry.md) and pick one capability. Its specification names real files, routes and tests.
- [ ] `python3 -m unittest tests.test_capabilities tests.test_cross_phase` ends in `OK`.
- [ ] Break it on purpose: add `"TL-DATA-001"` to the `depends_on` of TL-DATA-002 in `agents/registry.json`, run the check and read "circular dependency". Undo the change.
- [ ] `python3 -m throughline autotest` passes with the new **Capability registry matches the code** and **Server: capability gateway acts as the signed-in person** checks.
- [ ] Confirm nothing is exposed: no MCP server is installed, and [MCP readiness](../../agents/mcp-readiness.md) lists what a founder decision would have to approve.

## Permanent backlogs

**Phase 5 governance.** Maintain [TL-GOV-006](../../agents/governance/policies-agent.md) against both fictional mappings and hand-calculated adverse and no-action cases. Review false positives, missed patterns and approved threshold versions before extending coverage. Live authority checks, suppression profiles, MCP and reporting integrations require separate approval and verification.

**Phase 2.5 (trust, verification, security, integrity).** The [risk register](../phase-2.5/risk-register.md) stays the backlog: independent security review before real data, no tamper-proof archive, practice accounts only.

**Phase 3 (intake, data quality, orchestration).**

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | One fictional client mapping | Known limitation | Three since [Phase 4.5](../phase-4.5/README.md); add a mapping per client, never logic |
| 2 | No human review or correction time recorded yet | Measurement | Record minutes per delivery and step during pilot practice |
| 3 | Intake limits apply to the fictional exercise | Policy | Founder decision with the first client |
| 4 | Backups did not cover intake records | Confirmed defect | Fixed December 21, 2026; covered by the cross-phase test |

**Phase 3.5 (architecture, interoperability, governance).**

| # | Item | Type | Next step |
|---:|---|---|---|
| 1 | Gateway exposes reads only and runs in tests, not as a server | By design | Founder decision before any MCP adapter |
| 2 | Cancellation of a running stage is not supported; a later run resumes | Known limitation | Assess when long-running steps appear |
| 3 | Specifications for proposed capabilities are outlines | Future dependency | Complete each with its founder decision |
| 4 | Technical report describes the architecture briefly | Documentation | Expand in an appendix if a buyer asks |
