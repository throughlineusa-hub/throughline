# ThroughLine | Capabilities

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 3.5 decision](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and [agent rule](../agent-rule.md)

Each file here specifies one ThroughLine capability: what it is for, what it may and may not do, how it fails and how it is tested. They are **specifications, not AI subagents**. Code does the work, and the server enforces permissions; nothing in these files grants access.

- [Agent standard](agent-standard.md): the required template.
- [Lifecycle and cross-phase testing](agent-lifecycle.md): how every capability is built, kept and retired, and which tests tie the phases together.
- [Communication](agent-communication.md): the request and result contract between capabilities.
- [MCP readiness](mcp-readiness.md): how a future, separately approved MCP adapter would reach approved capabilities.
- [Registry](agent-registry.md): generated from [registry.json](registry.json), the authoritative list.

Check everything: `python3 -m throughline capabilities check`. After editing `registry.json`, run `python3 -m throughline capabilities render`.

| Agent ID | Capability | Status |
|---|---|---|
| [TL-DATA-001](data/intake-agent.md) | Intake | operational |
| [TL-DATA-002](data/mapping-agent.md) | Client mapping | operational |
| [TL-DATA-003](data/validation-agent.md) | Validation and quarantine | operational |
| [TL-DATA-004](data/ingestion-agent.md) | Delivery loading | operational |
| [TL-DATA-005](data/history-agent.md) | Reporting history | operational |
| [TL-ANL-001](analytics/reporting-agent.md) | Reporting | operational |
| [TL-ANL-002](analytics/monitoring-agent.md) | KPI monitoring | operational |
| [TL-ANL-003](analytics/alert-agent.md) | Alert management | operational |
| [TL-ANL-004](analytics/verification-agent.md) | Finding verification | operational |
| [TL-ANL-005](analytics/validation-scenarios-agent.md) | Independent validation | operational |
| [TL-ANL-006](analytics/dashboard-agent.md) | Property dashboard | operational |
| [TL-ORC-001](orchestration/workflow-orchestrator.md) | Run orchestration | operational |
| [TL-ORC-002](orchestration/reporting-automation-agent.md) | Reporting automation | operational |
| [TL-OPS-001](operations/backup-agent.md) | Backup and restore | operational |
| [TL-OPS-002](operations/testing-agent.md) | Auto-test and issue reporting | operational |
| [TL-OPS-003](operations/release-agent.md) | Release | operational |
| [TL-OPS-004](operations/availability-agent.md) | Availability keep-alive | operational |
| [TL-OPS-005](operations/hosting-agent.md) | Local hosting | operational |
| [TL-GOV-001](governance/access-control-agent.md) | Accounts and access control | operational |
| [TL-GOV-002](governance/registry-agent.md) | Capability registry and gateway | operational |
| [TL-GOV-003](governance/documentation-agent.md) | Documentation consistency | operational |
| [TL-CON-001](consulting/management-report-agent.md) | Management reporting | proposed |
| [TL-CON-002](consulting/recommendation-agent.md) | Investigation questions | proposed |
| [TL-CON-003](consulting/decision-agent.md) | Decision tracking | proposed |
| [TL-CON-004](consulting/outcome-agent.md) | Outcome measurement | proposed |
| [TL-CON-005](consulting/roi-agent.md) | Value and cost tracking | proposed |
