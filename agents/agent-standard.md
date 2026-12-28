# ThroughLine | Agent standard

**Version:** 1.1 · **Revision date:** December 28, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture), [Operational Stage 0-7 decision](../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy), and [agent rule](../agent-rule.md)

Every capability specification uses these sections, in this order, under `## ` headings. The registry check refuses a specification that lacks one, does not state its `Agent ID:`, or whose status differs from the registry.

| Section | What it must say |
|---|---|
| Identity | Agent ID, capability ID, version, operational stage (Stages 0–7), originating build phase, responsible role, status (Operational or Proposed), implementation reference, last verified, business authority |
| Mission | The business problem this capability addresses |
| Responsibilities | The work it performs |
| Out-of-Scope Responsibilities | What it must never do |
| Activation Conditions | Approved triggers and prerequisites |
| Inputs | Required and optional inputs, units, ownership, validation, sensitivity |
| Outputs | Structure, meaning, evidence references, status, limits |
| Dependencies | Upstream and downstream capabilities, as registered |
| Authorized Tools | Registered operations: kind, route or command, roles |
| Prohibited Tools and Actions | Forbidden operations |
| Permissions | Organization, property, role and operation limits; enforced by the server |
| Business Rules | Links to the business decisions and definitions |
| Execution Procedure | Ordered steps |
| Validation Requirements | Input, output and reconciliation checks |
| Backtest Requirements | Applicable three-backtest controls |
| Failure Handling | Classification and safe stopping |
| Recovery Procedure | Retry, recovery and interruption handling |
| Evidence and Audit Trail | What is recorded and kept |
| Communication Protocol | Approved interactions ([contract](agent-communication.md)) |
| Human Oversight | Analyst or founder decisions required |
| Security and Privacy | Access and disclosure limits |
| Performance and Cost Limits | Time, volume and cost bounds |
| Testing | Unit, integration, regression and failure tests |
| Evaluation Criteria | How success is shown |
| MCP Readiness | Proposed exposure and status |
| Versioning and Compatibility | How history and dependents are protected |
| Continuous Improvement | Where defects and measurements go |
| Retirement Procedure | Safe replacement or removal |
| Known Limitations | Unresolved issues |

**Write specifics.** Name the real files, routes, numbers and decisions. Link shared policy (the [agent rule](../agent-rule.md), [automation rule](../automation-rule.md), [decision log](../business/decision-log.md)) instead of copying it. A proposed capability says what is not yet decided and stays `human_approval` in the registry until built.

**Identifiers are permanent.** `TL-<AREA>-<NNN>` with AREA one of DATA, ANL, ORC, OPS, GOV, CON. A retired identifier is never reused.
