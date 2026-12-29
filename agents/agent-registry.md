# ThroughLine | Capability registry

**Registry version:** 2026-12-28.4 · **Generated from** [registry.json](registry.json) by `python3 -m throughline capabilities render`; do not edit by hand. · **Status:** Fictional prototype

Documentation only. This file never grants runtime permission; the server enforces access on every request. The Phase column records each capability's historical build phase; see [agent-lifecycle.md](agent-lifecycle.md) for the Operational Stage 0–7 execution and continuous-learning order.

| Agent ID | Capability | Category | Phase | Status | Depends on | Operations | Spec |
|---|---|---|---|---|---|---|---|
| TL-DATA-001 | Intake | data | 3 | operational | TL-DATA-002, TL-DATA-003 | 2 (read_only, state_changing) | [intake-agent.md](data/intake-agent.md) |
| TL-DATA-002 | Client mapping | data | 3 | operational | none (entry point) | 1 (read_only) | [mapping-agent.md](data/mapping-agent.md) |
| TL-DATA-003 | Validation and quarantine | data | 3 | operational | TL-DATA-002, TL-GOV-006 | 1 (read_only) | [validation-agent.md](data/validation-agent.md) |
| TL-DATA-004 | Delivery loading | data | 1 | operational | none (entry point) | 3 (read_only, state_changing) | [ingestion-agent.md](data/ingestion-agent.md) |
| TL-DATA-005 | Reporting history | data | 1 | operational | TL-DATA-004 | 4 (read_only, state_changing) | [history-agent.md](data/history-agent.md) |
| TL-ANL-001 | Reporting | analytics | 1 | operational | TL-DATA-005 | 1 (read_only) | [reporting-agent.md](analytics/reporting-agent.md) |
| TL-ANL-002 | KPI monitoring | analytics | 2 | operational | TL-ANL-001, TL-DATA-005 | 6 (administrative, read_only, state_changing) | [monitoring-agent.md](analytics/monitoring-agent.md) |
| TL-ANL-003 | Alert management | analytics | 2 | operational | TL-ANL-002 | 5 (read_only, state_changing) | [alert-agent.md](analytics/alert-agent.md) |
| TL-ANL-004 | Finding verification | analytics | 2.5 | operational | TL-DATA-005, TL-ANL-001, TL-ANL-003 | 1 (read_only) | [verification-agent.md](analytics/verification-agent.md) |
| TL-ANL-005 | Independent validation | analytics | 2.5 | operational | TL-ANL-002 | 1 (read_only) | [validation-scenarios-agent.md](analytics/validation-scenarios-agent.md) |
| TL-ANL-006 | Property dashboard | analytics | 1 | operational | TL-ANL-001, TL-DATA-005, TL-GOV-001 | 5 (read_only) | [dashboard-agent.md](analytics/dashboard-agent.md) |
| TL-ORC-001 | Run orchestration | orchestration | 3 | operational | TL-DATA-001, TL-DATA-003, TL-ORC-002, TL-ANL-002, TL-OPS-002, TL-ANL-008 | 5 (read_only, state_changing) | [workflow-orchestrator.md](orchestration/workflow-orchestrator.md) |
| TL-ORC-002 | Reporting automation | orchestration | 1 | operational | TL-DATA-005, TL-ANL-001 | 3 (read_only, state_changing) | [reporting-automation-agent.md](orchestration/reporting-automation-agent.md) |
| TL-OPS-001 | Backup and restore | operations | 2.5 | operational | TL-DATA-005, TL-ANL-003 | 1 (administrative) | [backup-agent.md](operations/backup-agent.md) |
| TL-OPS-002 | Auto-test and issue reporting | operations | 0 | operational | none (entry point) | 5 (administrative, read_only) | [testing-agent.md](operations/testing-agent.md) |
| TL-OPS-003 | Release | operations | 3 | operational | TL-OPS-002, TL-GOV-003, TL-ORC-002 | 1 (administrative) | [release-agent.md](operations/release-agent.md) |
| TL-OPS-004 | Availability keep-alive | operations | 0 | operational | TL-OPS-003, TL-OPS-005 | 2 (administrative, read_only) | [availability-agent.md](operations/availability-agent.md) |
| TL-OPS-005 | Local hosting | operations | 0 | operational | TL-GOV-001 | 3 (administrative, read_only) | [hosting-agent.md](operations/hosting-agent.md) |
| TL-GOV-001 | Accounts and access control | governance | 0 | operational | none (entry point) | 18 (administrative, read_only, state_changing) | [access-control-agent.md](governance/access-control-agent.md) |
| TL-GOV-002 | Capability registry and gateway | governance | 3.5 | operational | TL-GOV-001 | 5 (human_approval, read_only) | [registry-agent.md](governance/registry-agent.md) |
| TL-GOV-003 | Documentation consistency | governance | 0 | operational | TL-GOV-002 | 1 (read_only) | [documentation-agent.md](governance/documentation-agent.md) |
| TL-CON-001 | Management reporting | consulting | 4 | operational | TL-ANL-004, TL-ANL-003, TL-ANL-001 | 4 (read_only, state_changing) | [management-report-agent.md](consulting/management-report-agent.md) |
| TL-CON-002 | Investigation questions | consulting | 4 | operational | TL-CON-001 | 1 (read_only) | [recommendation-agent.md](consulting/recommendation-agent.md) |
| TL-CON-003 | Decision tracking | consulting | 5 | operational | TL-CON-001, TL-CON-010 | 2 (read_only, state_changing) | [decision-agent.md](consulting/decision-agent.md) |
| TL-CON-004 | Outcome measurement | consulting | 5 | operational | TL-CON-003, TL-DATA-005, TL-DATA-006, TL-CON-012 | 4 (read_only, state_changing) | [outcome-agent.md](consulting/outcome-agent.md) |
| TL-CON-005 | Value and cost tracking | consulting | 5 | operational | TL-CON-004 | 2 (read_only, state_changing) | [roi-agent.md](consulting/roi-agent.md) |
| TL-CON-006 | Report review and approval | consulting | 4 | operational | TL-CON-001 | 2 (human_approval, state_changing) | [report-review-agent.md](consulting/report-review-agent.md) |
| TL-DATA-006 | Services engagement records | data | 4.5 | operational | TL-DATA-001, TL-DATA-002, TL-DATA-003, TL-ANL-002, TL-GOV-006, TL-CON-007 | 2 (read_only, state_changing) | [services-ledger-agent.md](data/services-ledger-agent.md) |
| TL-GOV-004 | Engagement access | governance | 4.5 | operational | TL-GOV-001 | 6 (administrative, read_only, state_changing) | [engagement-access-agent.md](governance/engagement-access-agent.md) |
| TL-GOV-005 | Corrections and disclosure incidents | governance | 4.5 | operational | TL-CON-001, TL-CON-006, TL-GOV-001 | 4 (read_only, state_changing) | [corrections-agent.md](governance/corrections-agent.md) |
| TL-CON-007 | Methodology templates | consulting | 4.5 | operational | none (entry point) | 4 (human_approval, read_only) | [method-agent.md](consulting/method-agent.md) |
| TL-CON-008 | Decision briefing | consulting | 4.5 | operational | TL-CON-001, TL-CON-007, TL-CON-009, TL-CON-010 | 1 (read_only) | [briefing-agent.md](consulting/briefing-agent.md) |
| TL-CON-009 | Change direction and target status | consulting | 4.5 | operational | TL-ANL-001 | 1 (state_changing) | [assessment-agent.md](consulting/assessment-agent.md) |
| TL-CON-010 | Recommendation records | consulting | 4.5 | operational | TL-CON-001, TL-CON-006 | 4 (human_approval, state_changing) | [recommendation-record-agent.md](consulting/recommendation-record-agent.md) |
| TL-CON-011 | Engagement reporting | consulting | 4.5 | operational | TL-DATA-006, TL-CON-001, TL-CON-007, TL-CON-009 | 1 (read_only) | [engagement-report-agent.md](consulting/engagement-report-agent.md) |
| TL-CON-012 | Outcome check demonstration | consulting | 4.5 | operational | TL-DATA-006, TL-CON-009, TL-CON-010 | 1 (read_only) | [outcome-check-agent.md](consulting/outcome-check-agent.md) |
| TL-CON-013 | Engagement scope | consulting | 4.5 | operational | TL-DATA-006, TL-CON-009, TL-GOV-004 | 10 (read_only, state_changing) | [engagement-scope-agent.md](consulting/engagement-scope-agent.md) |
| TL-GOV-006 | Policies and risk control points | governance | 5 | operational | TL-GOV-001, TL-GOV-002, TL-GOV-004 | 10 (read_only) | [policies-agent.md](governance/policies-agent.md) |
| TL-CON-014 | Ask ThroughLine business assistant | consulting | 5 | proposed | TL-ANL-004, TL-GOV-006 | 1 (human_approval) | [throughline-assistant.md](advisory/throughline-assistant.md) |
| TL-ANL-007 | Fictional readiness and quarterly board view | analytics | 5 | operational | TL-GOV-006 | 2 (read_only) | [board-view.md](analytics/board-view.md) |
| TL-ANL-008 | Continuous Learning Engine and Calibration Ledger | analytics | 5 | operational | TL-DATA-005, TL-ANL-001, TL-ANL-002, TL-ANL-003, TL-ANL-004, TL-GOV-006, TL-CON-007 | 4 (state_changing) | [continuous-learning-agent.md](analytics/continuous-learning-agent.md) |
| TL-GOV-007 | Internal Learning Review Center | governance | 5 | operational | TL-GOV-001, TL-GOV-004, TL-GOV-006, TL-ANL-008, TL-CON-003, TL-CON-004, TL-CON-005, TL-CON-007 | 3 (human_approval, read_only, state_changing) | [learning-review-center-agent.md](governance/learning-review-center-agent.md) |

## Used by

Downstream capabilities, so a change can be checked against everything that relies on it.

- **TL-DATA-001 Intake:** TL-ORC-001, TL-DATA-006
- **TL-DATA-002 Client mapping:** TL-DATA-001, TL-DATA-003, TL-DATA-006
- **TL-DATA-003 Validation and quarantine:** TL-DATA-001, TL-ORC-001, TL-DATA-006
- **TL-DATA-004 Delivery loading:** TL-DATA-005
- **TL-DATA-005 Reporting history:** TL-ANL-001, TL-ANL-002, TL-ANL-004, TL-ANL-006, TL-ORC-002, TL-OPS-001, TL-CON-004, TL-ANL-008
- **TL-ANL-001 Reporting:** TL-ANL-002, TL-ANL-004, TL-ANL-006, TL-ORC-002, TL-CON-001, TL-CON-009, TL-ANL-008
- **TL-ANL-002 KPI monitoring:** TL-ANL-003, TL-ANL-005, TL-ORC-001, TL-DATA-006, TL-ANL-008
- **TL-ANL-003 Alert management:** TL-ANL-004, TL-OPS-001, TL-CON-001, TL-ANL-008
- **TL-ANL-004 Finding verification:** TL-CON-001, TL-CON-014, TL-ANL-008
- **TL-ANL-005 Independent validation:** no registered consumer (end of a workflow)
- **TL-ANL-006 Property dashboard:** no registered consumer (end of a workflow)
- **TL-ORC-001 Run orchestration:** no registered consumer (end of a workflow)
- **TL-ORC-002 Reporting automation:** TL-ORC-001, TL-OPS-003
- **TL-OPS-001 Backup and restore:** no registered consumer (end of a workflow)
- **TL-OPS-002 Auto-test and issue reporting:** TL-ORC-001, TL-OPS-003
- **TL-OPS-003 Release:** TL-OPS-004
- **TL-OPS-004 Availability keep-alive:** no registered consumer (end of a workflow)
- **TL-OPS-005 Local hosting:** TL-OPS-004
- **TL-GOV-001 Accounts and access control:** TL-ANL-006, TL-OPS-005, TL-GOV-002, TL-GOV-004, TL-GOV-005, TL-GOV-006, TL-GOV-007
- **TL-GOV-002 Capability registry and gateway:** TL-GOV-003, TL-GOV-006
- **TL-GOV-003 Documentation consistency:** TL-OPS-003
- **TL-CON-001 Management reporting:** TL-CON-002, TL-CON-003, TL-CON-006, TL-GOV-005, TL-CON-008, TL-CON-010, TL-CON-011
- **TL-CON-002 Investigation questions:** no registered consumer (end of a workflow)
- **TL-CON-003 Decision tracking:** TL-CON-004, TL-GOV-007
- **TL-CON-004 Outcome measurement:** TL-CON-005, TL-GOV-007
- **TL-CON-005 Value and cost tracking:** TL-GOV-007
- **TL-CON-006 Report review and approval:** TL-GOV-005, TL-CON-010
- **TL-DATA-006 Services engagement records:** TL-CON-004, TL-CON-011, TL-CON-012, TL-CON-013
- **TL-GOV-004 Engagement access:** TL-CON-013, TL-GOV-006, TL-GOV-007
- **TL-GOV-005 Corrections and disclosure incidents:** no registered consumer (end of a workflow)
- **TL-CON-007 Methodology templates:** TL-DATA-006, TL-CON-008, TL-CON-011, TL-ANL-008, TL-GOV-007
- **TL-CON-008 Decision briefing:** no registered consumer (end of a workflow)
- **TL-CON-009 Change direction and target status:** TL-CON-008, TL-CON-011, TL-CON-012, TL-CON-013
- **TL-CON-010 Recommendation records:** TL-CON-003, TL-CON-008, TL-CON-012
- **TL-CON-011 Engagement reporting:** no registered consumer (end of a workflow)
- **TL-CON-012 Outcome check demonstration:** TL-CON-004
- **TL-CON-013 Engagement scope:** no registered consumer (end of a workflow)
- **TL-GOV-006 Policies and risk control points:** TL-DATA-003, TL-DATA-006, TL-CON-014, TL-ANL-007, TL-ANL-008, TL-GOV-007
- **TL-CON-014 Ask ThroughLine business assistant:** no registered consumer (end of a workflow)
- **TL-ANL-007 Fictional readiness and quarterly board view:** no registered consumer (end of a workflow)
- **TL-ANL-008 Continuous Learning Engine and Calibration Ledger:** TL-ORC-001, TL-GOV-007
- **TL-GOV-007 Internal Learning Review Center:** no registered consumer (end of a workflow)

## Gateway tools (documented, not exposed)

| Tool | Capability | Route | Parameters |
|---|---|---|---|
| `list_capabilities` | TL-GOV-002 Capability registry and gateway | registry | none |
| `get_run_status` | TL-ORC-001 Run orchestration | GET /api/runs | none |
| `get_verified_kpi` | TL-ANL-006 Property dashboard | GET /api/monthly | as_of, scope |
| `get_reporting_history` | TL-DATA-005 Reporting history | GET /api/cutoffs | none |
| `list_alerts` | TL-ANL-003 Alert management | GET /api/alerts | from, kind, kpi, priority, q, scope, sort, status, to |
| `verify_finding` | TL-ANL-004 Finding verification | GET /api/verify | as_of, key, period, scope, settings, stage, urgency, view, week |
| `get_data_quality_summary` | TL-ORC-001 Run orchestration | GET /api/runs | none |
| `get_processing_metrics` | TL-ORC-001 Run orchestration | GET /api/runs | none |
| `list_management_reports` | TL-CON-001 Management reporting | GET /api/reports | none |
| `get_management_summary` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_report_findings` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_report_evidence` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_historical_comparison` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_report_quality` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_investigation_questions` | TL-CON-001 Management reporting | GET /api/reports/detail | id, version |
| `get_report_versions` | TL-CON-001 Management reporting | GET /api/reports | none |
