# ThroughLine | Capability lifecycle and cross-phase testing

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../agent-rule.md)

## Lifecycle

Business requirement → customer discovery or engineering evidence → specification → architecture assessment → dependency assessment → implementation → independent verification → integration testing → controlled release → operational monitoring → feedback and measurement → continuous improvement → versioning or controlled retirement.

| Stage | Where it happens in ThroughLine |
|---|---|
| Requirement and evidence | [Decision log](../business/decision-log.md), [brief](../business/brief.md), discovery notes |
| Specification | A file in this folder, registered in [registry.json](registry.json) |
| Architecture and dependencies | `depends_on` in the registry; cycle and status checks |
| Implementation | `throughline/`, reviewed SQL in `throughline/sql/` |
| Independent verification | `python3 -m throughline.validation`, Verify this finding |
| Integration testing | [`tests/test_cross_phase.py`](../tests/test_cross_phase.py) |
| Controlled release | `python3 -m throughline release` |
| Operational monitoring | Auto-test issue reports, keep-alive uptime, run records |
| Feedback and improvement | Phase backlogs; limitations to the founder |
| Versioning and retirement | Engine and rules versions; retirement checklist below |

## Phases as permanent responsibilities

| Phase | Permanent responsibility | Backlog |
|---|---|---|
| 1 | Reporting accuracy, automation reliability, historical continuity | [Phase 1](../docs/phase-1/backlog.md) |
| 2 | Monitoring accuracy, alert quality, detection effectiveness | [Phase 2](../docs/phase-2/backlog.md) |
| 2.5 | Trust, verification, security, engineering integrity | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| 3 | Intake reliability, data quality, orchestration | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| 3.5 | Architecture, interoperability, continuous governance | [Phase 3.5 README](../docs/phase-3.5/README.md#permanent-backlogs) |
| 4 to 8 | Management reporting; decisions and outcomes; onboarding; operational efficiency; AI evaluation | Proposed; specifications under `agents/consulting/` as they are approved |

Every sprint asks what it changes in earlier phases. Example for Phase 5 outcome tracking: Phase 1 keeps the reported baseline; Phase 2 keeps the alert that found the problem; Phase 2.5 verifies the evidence; Phase 3 validates later deliveries; Phase 3.5 keeps the interfaces compatible; Phase 4 keeps the original management report; Phase 5 compares the outcome with the original baseline.

## Cross-phase tests

| Integration | Shown by (tests/test_cross_phase.py) |
|---|---|
| Phase 3 → 1 | Accepted intake deliveries produce reports equal to the reviewed SQL |
| Phase 1 → 2 | Monitoring reads exactly the verified cutoffs and finds the six worked answers |
| Phase 2 → 2.5 | Every recorded alert check replays through Verify this finding |
| Phase 3 → 2.5 | Every accepted delivery is traceable by fingerprint; a backup restores it |
| Phase 1 → 2.5 | Rebuilding a cutoff after later loads gives the same report |
| Phase 3.5 → earlier | The gateway reads only through existing routes, and a repeat changes nothing |
| 1 to 3.5 → 4 and 5 | Proposed consulting capabilities depend only on registered, verified sources; reading through the gateway leaves reports and evidence unchanged |
| Broken dependencies | A held delivery stops downstream loading; a broken report stops monitoring with history untouched; an unavailable workspace gives a controlled failure; another organization is refused |

## Retirement checklist

1. List dependents from the registry's "Used by" section.
2. Keep the historical evidence and the version that produced it readable.
3. Provide a replacement or a manual fallback.
4. Mark the capability `retired` in the registry; never reuse its identifier.
5. Pass the release check.
