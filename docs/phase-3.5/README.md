# ThroughLine | Phase 3.5 continuous engineering and agent-ready architecture (Cross-Cutting Stages 0–7)

**Version:** 1.1 · **Revision date:** December 28, 2026 · **Status:** Testing checklist and permanent backlogs, fictional prototype · **Authority:** [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Operational Stage 0-7 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [agent rule](../../agent-rule.md)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Build Phase 3.5 is the **cross-cutting spine across Stages 0–7** (registering every capability, wiring cross-stage contracts, and preparing the Stage 4 read-only MCP gateway and Stage A offline sandbox). Why it sits across every stage: ThroughLine can only learn from itself safely when every component—from Stage 1 intake through the Stage 6 Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational)—has an explicit contract, versioned dependencies, and cross-stage regression tests.

**Decision this serves:** Can every ThroughLine feature be found, checked, connected and maintained as part of one system, ready for a future, separately approved MCP integration, without rebuilding business logic?

**New terms.** A **capability** is one bounded piece of ThroughLine's work, such as intake or monitoring. Its **agent specification** is the Markdown file that says what it may and may not do; it is not an AI and grants no permission. The **registry** is the one list of capabilities. **MCP** (Model Context Protocol) is a standard way for an AI application to discover and call tools; only the Stage A offline fictional sandbox (`throughline/mcp_sandbox.py`) runs in-process today, with no network server exposed. A **gateway** is the single, checked door a future MCP adapter would use.

## What was built

| Requirement | Evidence |
|---|---|
| Operational Stages 0–7 & permanent lifecycles; no isolated features | [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Stage 0-7 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), [Sandbox MCP & Continuous Learning decision](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), [agent rule](../../agent-rule.md), [AGENTS.md section 12](../../AGENTS.md#12-keep-every-capability-connected-and-maintained) |
| Phase 1 and 2 lifecycle assessments and backlogs | [Phase 1](../phase-1/backlog.md), [Phase 2](../phase-2/backlog.md) |
| Every existing capability inventoried, with a permanent identifier and its own specification | 21 operational and 5 proposed at Phase 3.5 completion (now 41 operational and 1 proposed in the [registry](../../agents/agent-registry.md)); the check fails if any server route, Python module or command is unregistered |
| Agent standard, communication contract, lifecycle, MCP readiness & scope requirements | [agents/](../../agents/README.md), [MCP scope requirements](../../agents/mcp-scope-requirements.md) |
| Machine-readable registry with automated checks | [`agents/registry.json`](../../agents/registry.json), [`capabilities.py`](../../throughline/capabilities.py); runs in the documentation check, auto-test and release |
| Fictional MCP interface & Stage A offline sandbox tests | [`tests/test_capabilities.py`](../../tests/test_capabilities.py), [`tests/test_mcp_sandbox.py`](../../tests/test_mcp_sandbox.py), and the gateway tests in [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) |
| Cross-phase integration with broken dependencies | [`tests/test_cross_phase.py`](../../tests/test_cross_phase.py) |
| Stage 5 & 6 (Phase 4 & 5) dependencies | Fictional local `TL-ANL-008`, `TL-CON-003`–`005`, `TL-CON-007`, and `TL-GOV-007` operational (`tests/test_learning_engine.py`, `tests/test_tcle_scenarios.py`); `TL-CON-014` remains proposed; a test confirms consulting contracts rest on verified history |
| A defect found by the cross-phase test, and fixed | Backups left out Phase 3 intake and run records; a restored workspace lost which deliveries were accepted. [`backup.py`](../../throughline/backup.py) now copies them |

## Check it yourself

- [ ] `python3 -m throughline capabilities check` prints `OK`. At the end of Phase 3.5 it listed 26 capabilities (21 operational, 5 proposed); [Phase 4](../phase-4/README.md) listed 27 (24 operational, 3 proposed), and [Phase 4.5](../phase-4.5/README.md) listed 37 (34 operational, 3 proposed). With the policy engine, proposed assistant, [offline board view](../../agents/analytics/board-view.md), operational fictional [Continuous Learning Engine](../../agents/analytics/continuous-learning-agent.md) (`TL-ANL-008`), fictional Phase 5 decision/outcome/economics tracking (`TL-CON-003`–`005`), and the [Internal Learning Review Center](../../agents/governance/learning-review-center-agent.md) (`TL-GOV-007`), it lists 42 (41 operational, 1 proposed).
- [ ] Open [agent-registry.md](../../agents/agent-registry.md) and pick one capability. Its specification names real files, routes and tests.
- [ ] `python3 -m unittest tests.test_capabilities tests.test_mcp_sandbox tests.test_learning_engine tests.test_cross_phase` ends in `OK`.
- [ ] Break it on purpose: add `"TL-DATA-001"` to the `depends_on` of TL-DATA-002 in `agents/registry.json`, run the check and read "circular dependency". Undo the change.
- [ ] `python3 -m throughline autotest` passes with the new **Capability registry matches the code** and **Server: capability gateway acts as the signed-in person** checks.
- [ ] Confirm nothing is exposed over a network: only the Stage A offline in-process sandbox runs (`python3 -m throughline mcp-sandbox`), and [MCP readiness](../../agents/mcp-readiness.md) plus [MCP scope requirements](../../agents/mcp-scope-requirements.md) list what ThroughLine and the client must complete before live activation.

## Permanent backlogs

**Stage 0/3/6 governance & continuous learning (Phase 5+).** Maintain [TL-GOV-006](../../agents/governance/policies-agent.md) (intake screening, sensitivity-tiered AI routing, and read-only `σ`/ERM scoring) and the fictional Tier 1 [Continuous Learning Engine & Calibration Ledger](../../agents/analytics/continuous-learning-agent.md) (`TL-ANL-008`) against hand-calculated adverse, quiet, and deliberately broken cases. Review false positives, missed patterns, configurable client statistical window settings, and approved threshold versions before extending coverage. Activate Stage B/C live MCP transport, Tier 2 runtime AI synthesis, live authority checks, suppression profiles, and automated board reporting only after separate founder approval and verification.

**Phase 2.5 (Stage 4 & 7 — trust, verification, security, integrity).** The [risk register](../phase-2.5/risk-register.md) stays the backlog: independent security review before real data, no tamper-proof archive, practice accounts only.

**Phase 3 (Stage 1 & 7 — intake, data quality, orchestration).**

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
