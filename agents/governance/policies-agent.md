# ThroughLine | Policies and risk control-points agent

**Version:** 1.2 · **Revision date:** December 27, 2026 · **Status:** Operational for [fictional Tier 1 intake screening, lifecycle policy gates, URL allowlist hygiene, sigma/ERM/ROI scoring, and read-only CLI](../../business/decision-log.md#2026-12-27--tier-1-intake-screening-and-sigma-scoring) only. Live HTTP routes, MCP exposure, outbound regulatory fetching, and Tier 2 runtime agents remain the [governance design](../../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance), not a claim of production enforcement.

## Identity

- Agent ID: TL-GOV-006
- Capability ID: TL-GOV-006
- Version: 1.2.0 · interface 1
- Operational stage: Stage 0 — Governance, Policy & Scope (cross-cutting policy gates) & Stage 3 (Tier 1 σ/ERM risk scoring)
- Originating build phase: Phase 5 / Governance Foundation
- Responsible role: ThroughLine Governance & Risk Lead (Founder / Compliance Reviewer)
- Status: Operational (Tier 1 subset)
- Implementation reference: [policies.py](../../throughline/policies.py) and [risk_engine.py](../../throughline/risk_engine.py), called by [intake](../../throughline/intake.py), [services](../../throughline/services.py), and `CLI policies`
- Last verified: See the December 27 change record and local auto-test report for the tested revision.
- Business authority: Founder direction (December 26, 2026 — AI-native two-tier architecture, industry-agnostic risk modeling, lifecycle governance, and explicit control points), informed by discovery feedback from a consulting firm Chief Compliance Officer; [hybrid model](../../business/decision-log.md#2026-12-20--hybrid-model); [Phase 3.5 decision](../../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture)

This is a ThroughLine governance specification under the [agent rule](../../agent-rule.md) and [agent standard](../agent-standard.md). Written rules describe required controls; deterministic code enforces them on every request, and no runtime AI agent can override or bypass them.

## Mission

Define and enforce how ThroughLine thinks about **all aspects of risk**, establishes explicit **"We will not engage in this activity"** refusal boundaries, prevents prohibited personal or regulated data from entering any store or Model Context Protocol (MCP) agent feed, and structures every workflow into auditable **lifecycles** across any industry (including management consulting, investment management clients, community health centers under approved exceptions, and general small businesses).

## Responsibilities

- Maintain ThroughLine's industry-agnostic **Risk & Control-Point Policy Catalog** covering privacy/data exclusion, AI/MCP boundaries, deterministic integrity, operational/integration risk, concentration/exposure risk, regulatory reference hygiene, and governance reporting cadence.
- Enforce hard **"We will not engage in this activity"** control points before data intake, before MCP tool exposure, before AI inference or visualization drafting, and before any report release.
- Gate every workflow through explicit **system lifecycle checkpoints** so no record, model, visualization, risk heat map, or agent runs without defined entry, verification, review, retention, and retirement controls.
- Support compliance teams in setting up deterministic, auditable **rules of control** (such as prohibited-field blockers, small-cell suppression thresholds, monthly interim variance/standard-deviation triggers, and quarterly board escalation paths).
- Enforce the strict separation between **private client MCP data** (internal/local only) and **public regulatory reference retrieval** (e.g., read-only public fetches from approved government domains such as `https://www.sec.gov/`).
- Produce plain-language policy refusal records whenever an input, tool call, visualization request, or workflow step violates a control point.

### Explicit Refusal Control Points ("We Will Not Engage in This Activity")

ThroughLine treats clear written refusals as primary risk controls. Where a control point applies, ThroughLine states unambiguously: **"We will not engage in this activity."** Deterministic code enforces these blocks so prohibited data never enters models or agent MCP feeds.

| Control ID | Risk domain | Policy statement ("We will not engage in this activity") | Concrete example & technical enforcement |
|---|---|---|---|
| `CP-PRIV-001` | Payment & financial credentials | **We will not collect credit card numbers, payment credentials, bank account/routing numbers, or source-system passwords.** | Example: *"We will not collect credit card information from clients or end customers, so payment data is never stored or pulled into any model or MCP agent feed."* Blocked at intake schema validation and field allowlist; delivery quarantined whole on detection. |
| `CP-PRIV-002` | Prohibited personal identifiers (PII) | **We will not collect Social Security numbers, government IDs, personal home addresses, raw contact lists, or unnecessary personal identifiers.** | Intake accepts only pre-approved coded keys and aggregated or de-identified operational/financial fields. Any prohibited column or pattern fails closed before entering storage or MCP. |
| `CP-PRIV-003` | Protected Health Information (PHI) without full authorization | **We will not ingest patient names, medical charts, MRNs, exact patient-linked visit dates, small-cell identifying groups, or 42 CFR Part 2 sensitive service-line records without a separate founder decision, signed BAA, and verified HIPAA controls.** | For the Family Health Center of Worcester exception, Phase 1 permits only Compliance-approved, pre-aggregated operational summaries with a Compliance-set small-cell suppression floor. |
| `CP-CODE-001` | Deterministic core integrity | **Runtime AI agents will not overturn, rewrite, or bypass hard-coded deterministic calculations, access rules, backtests, or policy gates.** | All metrics, standard deviations, reconciliations, and authorization checks run in reviewed deterministic code. Agents read verified outputs via MCP only; they cannot alter formulas or override holds. |
| `CP-MCP-001` | Bounded data inference | **Runtime AI agents will not make client-specific inferences from unauthorized files, raw databases, unverified external rumors, or cross-client data outside the scoped MCP gateway.** | Agents receive only scoped, policy-cleared payloads from the MCP gateway for the active organization/engagement. Unknown values remain unknown. |
| `CP-AI-001` | Sensitivity-tiered cloud egress control | **We will not send high-sensitivity/regulated client data to cloud AI, and we will never send any private client data to consumer/training cloud AI or unauthorized web-fetch endpoints.** | High-sensitivity/regulated data (investment-management end-client financials, regulated health center records, strict-NDA work) stays strictly on **local AI servers only**. Under the [December 28 decision](../../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), standard-sensitivity small-business operational data may optionally use an opt-in, **single-tenant, zero-data-retention / no-training enterprise cloud AI endpoint** only with explicit written client consent (continuing to exclude `CP-PRIV-001`–`003` fields). Public regulatory fetches (`sec.gov`, etc.) remain strictly zero-client-data outbound. |
| `CP-AI-002` | Autonomous model training on client data | **We will not train, fine-tune, or update shared AI model weights using client records or private engagements.** | Prevents cross-client leakage, silent drift, and catastrophic forgetting. Continuous learning (`TL-ANL-008`) runs an always-on Calibration Ledger inside each client's boundary and captures cross-client lessons strictly through human-reviewed, versioned, data-free methodology templates (`TL-CON-007`) and regression tests. |
| `CP-DEC-001` | Prohibited individual, legal, clinical, or fiduciary judgments | **We will not rank individual employees, clinicians, or portfolio managers; screen or evict tenants; make clinical decisions; or issue legal opinions, formal SEC compliance rulings, or investment advice.** | ThroughLine measures process steps, organizational risk hotspots, and policy reference gaps. Clients and their licensed counsel/boards own legal, clinical, investment, and personnel decisions. |
| `CP-PUB-001` | Unapproved release, bottom-line decision, or write-back | **No agent will approve a report, alter a signed scope agreement, promote a rule/model change, make a bottom-line decision, write to a client source system, or distribute briefings externally without explicit human approval.** | Low-risk operational workflow tasks negotiated in writing with a client may run automatically under deterministic guardrails; every briefing, risk heat map, rule/model promotion, and bottom-line recommendation requires explicit human approval. |
| `CP-AUTH-001` | 4th-party NDA & subprocessor flow-down | **We will not ingest an end client's private financials through a consulting firm without written confirmation of NDA/subprocessor flow-down authority or approved anonymized summaries.** | Consulting engagements often place ThroughLine as a 4th party (`ThroughLine → Consulting Firm → Investment Manager → Investors`). Stage 0 blocks intake until end-client authority or anonymization scope is documented. |
| `CP-RET-001` | Regulatory books-and-records preservation before deletion | **We will not execute working-copy deletion before delivering an immutable closeout archive package to regulated clients that carry multi-year books-and-records duties (such as SEC Rule 204-2).** | At engagement closeout (Stage 7), deliver fingerprinted approved briefings, evidence receipts, and policy versions to the client's own archive first, then execute and confirm ThroughLine's working-copy deletion. |

### Industry-Agnostic Risk Model & Governance Cadence

ThroughLine's risk framework is **industry-agnostic** so the same structural discipline adapts across consulting firms, investment management clients, community health centers, and general small businesses through separate client configurations and mappings:

1. **Risk taxonomy (agnostic categories):**
   - *Privacy & data-collection risk* (unauthorized PII/PHI/payment fields, small-group re-identification).
   - *Integration & operational risk* (broken handoffs, messy multi-format exports, conflicting totals, policy misalignment).
   - *Concentration & exposure risk* (excessive reliance on one sector, vendor, client, clinic, or workflow bottleneck outside leadership's comfort bounds).
   - *Data quality & model risk* (missing denominators, stale cutoffs, unverified AI claims, hallucinated causes).
   - *Regulatory & policy alignment risk* (gaps between firm practices and public regulatory rules or internal governance charters).
   - *Scope & expectation risk* (deliverables drifting beyond agreed package boundaries without written sign-off).
2. **Risk heat maps & vulnerability grids (Red / Yellow / Green):**
   - Agents may help clients design and draft **visualizations and risk heat maps** (red/yellow/green grids mapping risk hotspots and points of vulnerability) strictly from verified Tier 1 metrics delivered through MCP.
   - Thresholds that separate green, yellow, and red zones (such as baseline ranges or standard-deviation bands) are **strictly client/board-configured and stored as versioned deterministic rules** (defaulting to `Not established` until agreed, so AI never invents live client targets). For **fictional demonstrations only**, a clearly labeled **Fictional Demo Template** (`±1σ = Yellow`, `±2σ = Red` from baseline) may be used to illustrate how statistical dispersion maps onto a risk grid.
   - Every hotspot highlights the verified figures, baseline, dispersion/standard deviation, coverage gaps, and **labeled hypotheses/questions for review**—never unproven causes.
   - **Quantitative Risk Scoring & Control ROI:** Risk assessments use **baseline-excluded sample standard deviation (`σ`)** as the base variance metric: compute `Baseline Mean (μ)` and `Baseline Std Dev (σ)` strictly on the **prior baseline window excluding the period being evaluated** (so a spike never dilutes its own baseline), apply explicit **adverse-direction** rules (only adverse moves raise risk alerts; favorable moves do not), handle **zero-variance flat baselines** without dividing by zero (`Shift from flat baseline`), and keep minimum-history provisional thresholds configurable per client profile (defaulting to flagging fewer than 6 prior periods as provisional until a client-specific versioned configuration is agreed). Map dispersion alongside a 5-tier ERM Scorecard (`Impact Sum × Likelihood`, 1–100) and **Systematic vs. Unsystematic** classification. Candidate controls may be prioritized with **Risk-Reduction ROI** (`((SLE × ARO × Mitigation %) − Cost) ÷ Cost × 100`), labeled illustrative and reported as `Unknown` if cost is zero or any input is missing.
   - **Fictional illustrative example (investment management):** If verified portfolio-level sector aggregates provided through MCP show exposure concentrated in one sector beyond the board's agreed comfort band (for example, exceeding baseline standard-deviation limits alongside changing macroeconomic indicators), the heat map flags the sector as a **red hotspot** and surfaces a review question for leadership and the board—without giving investment advice or ranking individual portfolio managers.
3. **Monthly interim & quarterly board reporting lifecycle:**
   - **Monthly interim reports:** Establish and track deterministic baselines and statistical spread (e.g., standard deviation / agreed risk bands) across approved risk dimensions; flag threshold crossings early for management and compliance review.
   - **Quarterly board reports:** Roll up verified monthly snapshots to show **risk progress, stability, or reduction** over the quarter alongside recorded leadership decisions, open remediation actions, and remaining unknowns.
4. **Public regulatory & macroeconomic reference (external route):**
   - Where approved for an engagement, a separate external read-only adapter may retrieve cleared public regulatory and macroeconomic text from an **industry-agnostic public allowlist** (initial proposed read-only domains: `https://www.sec.gov/` for securities/investment management, `https://fred.stlouisfed.org/`, `https://www.bls.gov/`, and `https://www.census.gov/` for macroeconomic and industry context, and `https://www.hhs.gov/` and `https://www.hrsa.gov/` for the planned Health Center Profile) so compliance and advisory teams can see relevant published rules and context.
   - Retrieved public material must record source URL, document title, publication date, and fetch timestamp; carry **zero** private client data in the outbound request; and be labeled **public reference only, not legal, clinical, or investment advice**.

### System Lifecycle Governance (Operational Stages 0–7)

Every ThroughLine capability, dataset, risk rule, visualization, continuous-learning proposal, and runtime agent operates inside the **eight-stage operational lifecycle** ([December 28 decision](../../business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)). No stage may skip its control gate:

| Operational stage | Required control point enforced | Gate outcome on failure |
|---|---|---|
| **Stage 0. Governance, Policy & Scope** | Confirm industry profile, decision owner, risk categories, agreed thresholds (or mark `Not established`), configurable client statistical window settings, negotiated workflow automation boundaries, explicit `"We will not engage"` exclusions, 4th-party NDA/subprocessor flow-down (`CP-AUTH-001`), and signed scope/data authority. | Block onboarding; no data intake permitted. |
| **Stage 1. Data Intake, Screening & Organization** | Screen original inputs for `CP-PRIV-001`–`003` prohibited fields **first**, profile messy formats, enforce field allowlist and client mapping, verify control totals, freshness, ordering, and deduplication. | Quarantine delivery whole with sanitized plain-language reason. |
| **Stage 2. Verified Modeling & Immutable History** | Run reviewed Tier 1 calculations (counts, rates, baselines, prior-window `σ`), apply small-group suppression, pass three disposable backtests, and store immutable versioned snapshots. | Hold affected metrics; mark unknown as unknown; keep prior history untouched. |
| **Stage 3. Signal Detection, Risk Scoring & Predictive Discovery** | Evaluate deterministic monitoring rules, `σ`/ERM risk scores, and proposed predictive blind-spot scanners (`TL-ANL-008`) with walk-forward backtests and explicit uncertainty bounds; record every signal in the always-on Calibration Ledger. | Suppress unreliable forecasts; hold comparisons on missing or conflicting evidence. |
| **Stage 4. Verification, MCP Packaging & Governed AI Synthesis** | Replay and verify findings (`Verify this finding`), package scoped read-only MCP payloads, and invoke certified runtime agents strictly through MCP with per-agent identity, delegated session, step/cost cap, and policy check to draft explanations and red/yellow/green heat maps. | Halt agent safely; fall back to manual analyst workflow. |
| **Stage 5. Briefing Assembly, Human Review & Controlled Release** | Independent analyst/reviewer checks every figure, visualization, regulatory citation, and hypothesis; release 1-page briefings, monthly interim, or quarterly board packages via approved channel; keep approved versions immutable with versioned corrections and same-day disclosure tracking. | Return to `Corrections Required`; block release; keep disclosure incident open until client notification is recorded. |
| **Stage 6. Decisions, Outcomes & Continuous Learning** | Record client decisions & hypotheses (`TL-CON-003`), compare actual later outcomes (`TL-CON-004`), continuously grade prior forecasts/early warnings in the always-on Calibration Ledger (`TL-ANL-008`), and require human approval before promoting client rule/window updates or data-free Methodology Templates (`TL-CON-007`). | Block silent threshold/model drift and block any client data from entering shared methodology templates. |
| **Stage 7. Platform Ops, Release & Closeout** | Enforce `autotest`, pre-release checks, verified backups, and immutable closeout archive handover (`CP-RET-001`, e.g., SEC Rule 204-2) before deleting working copies; revoke access immediately at closeout and retire unused rules cleanly. | Block release on failed checks; hold deletion until archive receipt is confirmed; flag overdue revocation. |

## Out-of-Scope Responsibilities

- Acting as legal counsel, a registered investment advisor, a clinical decision system, or an official SEC/HIPAA compliance auditor.
- Replacing deterministic SQL/Python calculations or server-side session authentication.
- Allowing any AI prompt, uploaded file, or external web page to override a policy control point.
- Granting live runtime permission by Markdown text alone.

## Activation Conditions

**Current boundary:** The existing local admin run or fictional CLI invokes screening on property and services deliveries. The internal scorer takes an ordered series from a single verified scope, newest observation last. Neither operation grants access; no HTTP, agent identity or MCP tool is added. Later gates below remain design requirements.

- **Pre-intake gate:** Before any client export or aggregated feed enters storage.
- **Pre-MCP gate:** On every MCP tool call between a runtime AI agent and deterministic capabilities.
- **Pre-external-fetch gate:** Before any public regulatory fetch (e.g., `https://www.sec.gov/`) leaves the outbound public adapter.
- **Pre-release gate:** Before any visualization, risk heat map, monthly interim report, or quarterly board report moves to human approval.

## Inputs

- Signed engagement scope, industry profile, and client-approved control-point configuration (e.g., prohibited fields, suppression floor, agreed risk bands/standard-deviation rules).
- Proposed intake metadata/schemas and control totals (never raw prohibited fields stored permanently).
- MCP tool request envelopes (`agent_id`, delegated user session, organization/engagement scope, requested tool, parameters).
- Allowlisted public regulatory source URLs for external reference requests.

Unknown or missing policy parameters stay `Unknown` or `Not established` and fail closed.

## Outputs

- Policy verdict (`allow`, `hold`, `deny`) with permanent Control ID (e.g., `CP-PRIV-001`), plain-language explanation, remediation step, and lifecycle stage.
- Client-facing **Control-Point Charter** summary (plain-language list of *"We will not engage in this activity"* commitments for compliance and board packets).
- Policy-cleared MCP payload metadata or blocked-request audit record (stripped of sensitive values).

## Dependencies

- **Upstream:** [TL-GOV-001 Accounts and access control](access-control-agent.md), [TL-GOV-002 Capability registry and gateway](registry-agent.md), [TL-GOV-004 Engagement access](engagement-access-agent.md)
- **Downstream:** [TL-DATA-003 Validation](../data/validation-agent.md) through [intake](../data/intake-agent.md) and [run orchestration](../orchestration/workflow-orchestrator.md); [TL-DATA-006 Services](../data/services-ledger-agent.md) for read-only scoring. Report, briefing and Tier 2 integrations are future work.

## Authorized Tools

Internal only: `screen_intake` evaluates decoded cells against trusted mappings before projection; `score_risk` returns the baseline size, provisional flag, mean, sample spread, signed z, adverse direction, rule provenance, status and band. The following HTTP tools remain proposed:

- `evaluate_policy_gate` · read only · proposed internal gate `POST /api/policies/evaluate` (internal service call only) · roles: `org_admin`, `analyst`, `operator_admin` (via signed-in session; no raw client rows to operators)
- `list_control_points` · read only · proposed `GET /api/policies/controls` · roles: `org_admin`, `analyst`, `consultant`, `operator_admin`
- `export_control_charter` · read only · proposed `GET /api/policies/charter` · roles: `org_admin`, `analyst`
- `validate_public_regulatory_url` · read only · proposed outbound allowlist check for public domains (e.g., `https://www.sec.gov/`) · roles: `org_admin`, `analyst`

## Prohibited Tools and Actions

- Modifying deterministic KPI formulas, thresholds, or historical approved reports.
- Accepting or storing raw prohibited PII/PHI/payment data "temporarily" to inspect it later.
- Sending any private client data, identifier, or prompt to external web-fetch or cloud AI services.
- Bypassing human sign-off, three-backtest gates, or server-side authorization.
- Executing shell commands, arbitrary SQL, or unallowlisted outbound network requests.

## Permissions

Enforced deterministically by the server on every request via `TL-GOV-001` and `TL-GOV-004`. Only a founder/authorized governance admin can change global refusal control points (`CP-*`); an organization admin may tighten (never loosen) organization-specific thresholds (such as a higher small-cell suppression floor or stricter risk bands) with full versioned audit history.

## Business Rules

- [Hybrid model](../../business/decision-log.md#2026-12-20--hybrid-model) — cloud/public external vs. internal/local boundary.
- [Agent rule](../../agent-rule.md) — universal operating rules, two-tier boundary, and capability lifecycle.
- [Verification standard](../../verify.md) — source-of-truth hierarchy and change-control gates.
- [Working rules](../../AGENTS.md) — privacy, verification, and non-ranking rules.
- [2026-12-26 founder decision](../../business/decision-log.md#2026-12-26--foundational-ai-native-two-tier-architecture-risk-policies-agent-and-lifecycle-governance) formally adopting `TL-GOV-006`, industry-agnostic risk heat maps, monthly/quarterly governance cadence, and allowlisted public regulatory fetching.

## Execution Procedure

1. Identify lifecycle stage, signed-in session, organization/engagement scope, and (if applicable) requesting `agent_id`.
2. Verify that global `"We will not engage in this activity"` control points (`CP-PRIV-*`, `CP-CODE-*`, `CP-MCP-*`, `CP-AI-*`, `CP-DEC-*`, `CP-PUB-*`) are intact and unmodified.
3. For intake or MCP payloads, scan schema and metadata against prohibited data classes and suppression rules; fail closed on any match or ambiguity.
4. For external regulatory lookups (e.g., `https://www.sec.gov/`), verify the destination domain is on the public allowlist and verify outbound parameters contain zero client-specific or private tokens.
5. For risk heat maps and monthly/quarterly reports, verify every figure traces to a deterministic Tier 1 snapshot, rule version, and agreed baseline/standard-deviation band.
6. Emit structured verdict (`allow`, `hold`, `deny`), log the policy decision without sensitive values, and route holds/denials to human review.

## Validation Requirements

- Prohibited-field test suite (credit card patterns, SSNs, patient names/exact dates, raw account numbers) must quarantine 100% of test deliveries before storage or MCP exposure.
- Cross-client and non-MCP inference tests must refuse any payload lacking verified MCP provenance or matching engagement scope.
- Outbound public-fetch tests must block unallowlisted URLs and reject any request containing synthetic client identifiers.
- Deterministic-override tests must prove no agent request can modify SQL/Python calculation rules or alter an approved report.

## Backtest Requirements

When implemented as part of automated intake, orchestration, or governance runs, policy evaluation must pass three disposable backtests under the [automation backtest rule](../../automation-rule.md), including clean passes and deliberately broken prohibited-data and unauthorized-tool cases.

## Failure Handling

**Fail closed.** If a policy rule file is missing, corrupted, ambiguous, or unreachable, halt intake, block MCP tool execution, block external fetches, and stop report generation. Return a plain-language hold reason and preserve prior verified reports untouched.

## Recovery Procedure

1. Inspect the sanitized policy-hold audit entry (Control ID, lifecycle stage, reason).
2. Remediate at the source (for example, remove prohibited columns from the client export, confirm a missing suppression floor or risk threshold with the client, or switch to manual analyst completion).
3. Re-run validation and three backtests on the corrected input; never force-skip a policy gate.

## Evidence and Audit Trail

In the local exercise, the run records the policy version. A restricted source stays in `incoming` for removal; the existing append-only intake database keeps a fingerprint and sanitized decision, and quarantine gets only a reason and fix. A repeat is screened again and remains blocked. Pending intake blocks backup. The scorer returns evidence references via `services.margin_risk` without writing a new finding. The full audit design below applies to future integrations.

Append-only, sanitized policy log recording timestamp, lifecycle stage, organization/engagement ID, initiating user session, `agent_id` (if invoked by an agent), Control ID evaluated, policy version, verdict (`allow`/`hold`/`deny`), and source/regulatory citation metadata. Never log rejected sensitive values (such as a blocked credit card string or PII field).

## Communication Protocol

Exchanges validated request and result envelopes per [agent communication](../agent-communication.md). Identity, organization, and engagement scope come strictly from the server-verified session plus registered `agent_id`—never self-asserted in a request body.

## Human Oversight

- Founder approves any change to global `"We will not engage"` control points, MCP exposure, or allowlisted regulatory domains.
- Client compliance officer / decision owner approves engagement-specific suppression floors, risk heat-map thresholds, and board reporting cadence.
- Human analyst reviews and approves every visualization, risk heat map, blind-spot observation, and regulatory note before client release.

## Security and Privacy

Private by default. Uncertain material is treated as restricted and held. Prohibited personal/payment/PHI fields are refused before storage so they never enter models or MCP feeds. No secrets or raw client records enter project files, logs, or hosted development assistants.

## Performance and Cost Limits

Policy checks must execute deterministically in milliseconds per intake/MCP call with zero external LLM cost. Public regulatory fetches require explicit per-run request caps, timeouts, and caching of verified public documents.

## Testing

Current: `tests/test_policies.py` checks hand answers, adverse and favorable changes, missing and flat windows, and sanitized refusals. `tests/test_cross_phase.py` checks orchestration, persistence and verified engagement evidence. Auto-test exercises a deliberately prohibited delivery and an independent score. Run within existing file and row limits; one pass per decoded table, no external cost or automatic retries. A corrected source restarts validation. These pure checks add no automated job; existing three-backtest gates remain mandatory.

Future tests for the rest of the design:
- `tests/test_policies.py` — unit tests for every `CP-*` refusal rule, fail-closed behavior, prohibited-data quarantine, allowlisted `sec.gov` fetch hygiene, and threshold/standard-deviation provenance.
- `tests/test_cross_phase.py` — end-to-end tests proving a policy hold blocks intake, MCP exposure, visualization drafting, and report release across phases without mutating prior history.

## Evaluation Criteria

- Zero prohibited personal/payment/PHI test records pass intake or reach MCP.
- Zero runtime agent actions can alter deterministic calculations, permissions, or approved reports.
- Every drafted risk heat map and monthly/quarterly governance summary traces 100% of numbers to Tier 1 snapshots and labels all interpretations as observations/hypotheses.
- Every blocked action produces an auditable, plain-language reason with no sensitive value leaked into logs.

## MCP Readiness

Proposed governance gate sitting **in front of** `capabilities.Gateway` ([MCP readiness](../mcp-readiness.md)). Not yet implemented or exposed. Exposing any MCP tool or activating any Tier 2 runtime agent requires a founder decision, passing three backtests, passing deliberately broken refusal tests, and a security review.

## Versioning and Compatibility

Version 1.1.0, interface 1. Policy catalog versions are immutable once applied to a verified run or approved monthly/quarterly report; raising a policy version never silently rewrites earlier verdicts or historical board packages.

## Continuous Improvement

Track policy holds, false positives, new regulatory domains, and client compliance feedback in the governance backlog (`docs/phase-3.5/README.md#permanent-backlogs` and future Phase 5 governance backlog) without adding raw client notes.

## Retirement Procedure

Global refusal control points (`CP-*`) may never be silently deleted. Retiring or replacing a policy rule requires a founder decision, dependency assessment across all registered capabilities and runtime agents, preservation of historical policy versions for audit replay, and passing the release check ([lifecycle](../agent-lifecycle.md)).

## Known Limitations

- Only the fictional mapped CSV/XLSX intake and read-only scoring are built. Field and pattern checks cannot certify arbitrary documents as de-identified. No live source authority, health profile, gateway enforcement, automated board reporting or release gate is implemented here.
- Public regulatory reference retrieval (e.g., `https://www.sec.gov/`) is proposed only and cannot substitute for qualified legal or regulatory counsel.
- Industry-specific compliance profiles (such as the planned Health Center Profile or an investment-management consulting configuration) require separate validation and client compliance sign-off before handling live records.
