# ThroughLine Information Systems Management & Verification Standard

**Role:** Project Information Systems Manager (ISM) control standard. This file is the main change-control and consistency authority for ThroughLine's project structure. It is loaded into OpenCode through [project settings](opencode.jsonc) and referenced by [working rules](AGENTS.md). Its job is to keep business decisions, data, measures, architecture, access, instructions, code, tests and published documents aligned.

**Authority boundary:** `verify.md` governs how changes are checked; it does not invent business policy, authorize client access, approve a price change, sign a client agreement or release a report. The founder's current decision in [decision-log.md](business/decision-log.md) and its governing business source remain authoritative. If the sources conflict or a material fact is missing, stop and ask the founder. Do not mark the change verified by assumption.

## 1. Information Systems Manager responsibilities

For each project change, the ISM control function must:

1. Maintain an accurate inventory of project information, systems, interfaces, owners, status, dependencies, permissions and verification methods.
2. Record the requested change, its business authority, its owner, affected systems and documents, its risks and its acceptance checks.
3. Keep one authoritative source for each business decision. Propagate approved changes to every affected Markdown file, code path, configuration, example, test, renderer and PDF.
4. Verify that data meanings, calculation rules, AI boundaries, privacy, access, costs, publication and current-versus-proposed status remain consistent end to end.
5. Record test evidence and unresolved exceptions. A passing script is evidence about the checks it runs, not a certificate that the service is secure, legally approved or ready for a client.

The founder is the decision owner. A named reviewer verifies the change. These roles can be performed by the same founder on a small change, but a second-person review is preferable for material pricing, privacy, access, financial or production changes.

## 2. Source-of-truth register

Use the source in the first column to decide what is approved. The other systems and documents must agree with it; they do not silently override it.

| Information area | Authoritative source | Required consistency checks |
|---|---|---|
| Audience and service | [Business brief](business/brief.md) and [founder decision log](business/decision-log.md) | Small businesses across industries; property management across asset types; no invented customer evidence. |
| Approved decision and limits | [Decision log](business/decision-log.md) | Owner, date, basis, limitations, affected files and review trigger are recorded. |
| Fees and offer | [Pricing](business/pricing.md) | No public fees. Confirm founder approval before discussing a private range. Verify scope and measurement plan against the [commercial rule](business-development-rule.md). |
| Feature and operating status | [Feature guide](business/mvp-skeleton.md) | Label implemented, proposed, conditional, later and excluded accurately. |
| Client measures | [KPI register](business/kpi-register.md) | Definitions, property type, denominator, source, status, missing values, access, cadence and audience agree. |
| Evidence and research limits | [Sources](business/sources.md) | HappyCo, Deltek and Buildium are measure-idea sources only, not targets or evidence of demand, results or buyer priorities. |
| Data and AI requirements | Decision log, [brief](business/brief.md) and [technical design](business/technical-background.md) | Cloud APIs are restricted to cleared external tasks; local AI is for approved internal analysis; source import is separately authorized and read-only. |
| Architecture and system lifecycle | [Technical design](business/technical-background.md), [architecture questions](architecture/00-system-overview.md) and feature guide | Diagrams, interfaces, current/proposed states, failure modes, permissions and tests agree. |
| Stakeholder publications | Approved business Markdown | PDFs are generated copies; their version, contact, links, contents, page counts and wording match the sources. |

If two authoritative business sources conflict, do not choose whichever is newer or more convenient. Show the founder both passages and obtain a decision before editing downstream material.

## 3. Controlled system inventory

Keep the following status accurate in the [feature guide](business/mvp-skeleton.md), [technical design](business/technical-background.md) and any affected handoff.

| System or component | Present status | ISM control |
|---|---|---|
| Project Markdown and decision records | Present; editable sources | Inventory recursively. Never store client records or raw interview notes here. |
| Python maintenance example | Present; fictional data only; offline | Verify against hand calculations. It is not a client importer or production KPI engine. |
| [Property reporting backend](docs/property-backend.md) | Present; offline fictional exercise only | Check the [fixed batch](synthetic/property-controls.json), SQL, cutoffs, aggregate denominators, withheld values, report and repeat runs against [known examples](synthetic/expected-results.md#fictional-backend-checks). Generated files stay local. The analyst preview contains all fictional scopes. |
| Fictional export mapper and historical store | Present; offline; only pinned fictional deliveries | Check both layouts against [history controls](synthetic/history-controls.json), reconcile each cumulative cutoff, prove retries add no rows, reject incomplete or changed inputs, preserve earlier reports, and compare stored file receipts. This is not a live importer or tamper-proof archive. |
| [Phase 1 reporting automation](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) | Present; on demand in Terminal or the fictional property firm's [Automation Center](docs/local-workspace.md#automation-center) | Verify all three prepared exports, the hand-checked medians, the last verified timeline, refused overlaps, incomplete and failed attempts, retry and role limits. The separate importer loads history. The firm's local `automation.sqlite` records attempts and their three backtests, not source rows. Confirm that a clean run passes three backtests and that a broken delivery is stopped by a backtest with the real files untouched ([automation backtest rule](automation-rule.md)). Retain it only with the local exercise. No scheduled business imports or report delivery. |
| [Phase 2 KPI monitoring and Alert Center](business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) | Present; on demand from the [Alert Center](docs/local-workspace.md#alert-center), `python3 -m throughline monitor` or after a successful reporting run; fictional rules and records only | Verify the worked answers (R01 sustained increase with 32 of 75 versus 22 of 67 open; R02 held for coverage and unknown July collection, never zero; A01 held at 4 of 8 reportable weeks), that a repeated run adds no alert or evidence, that a failed backtest leaves `alerts.sqlite` unchanged, that recorded evidence and the audit trail cannot be edited, and each role's limits. Rule thresholds in `synthetic/monitoring-rules.json` are exercise settings, not targets. No notification leaves the device. |
| [Phase 2.5 traceability, validation and recovery](business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) | Present; fictional only; [integrity assessment](docs/phase-2.5/integrity-assessment.md) and [release procedure](docs/phase-2.5/release-procedure.md) | Confirm **Verify this finding** rebuilds every weekly, monthly, review and alert result from verified reports within the person's scope and holds a finding when a report changed; `python3 -m throughline.validation` agrees with every hand answer and lists rule limitations without changing rules; `python3 -m throughline.recovery` refuses a damaged restore and preserves reports, assignments, decisions and evidence. Do not mark pilot or production ready without the evidence named in the readiness table. |
| [Phase 3 intake, validation and run orchestration](business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) | Present; local intake folder per organization; fictional exports and fictional client mappings only (this check uses the [property firm's](synthetic/mappings/FICTIONAL.json)); [Phase 3 checklist](docs/phase-3/README.md) | Confirm each messy export maps to the approved records for its cutoff; a missing column, unknown code, wrong unit, blank count, truncated, stale, empty or oversized file, conflicting duplicate, conflicting resubmission or out-of-order delivery is held whole with nothing loaded; a repeated delivery adds no records or alerts; a run killed part-way is finished by the next; a second run is refused; only the organization's admin sees its **Runs** tab and operators see run health only. `intake.sqlite` and `orchestrator.sqlite` record decisions and runs, not source rows. |
| [Phase 3.5 capability registry and agent architecture](business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) | Present; [agent rule](agent-rule.md), [`agents/`](agents/README.md) specifications and [`registry.json`](agents/registry.json); read-only gateway in tests only, no MCP server | Run `python3 -m throughline capabilities check`: no duplicate identifiers, missing specifications, broken references, missing tests, cycles, inconsistent permissions or proposed features marked as built, and every server route, module and command registered. Confirm [`tests/test_cross_phase.py`](tests/test_cross_phase.py) passes, including broken dependencies, and that the gateway refuses identity in a request. |
| [Phase 4 management reporting](business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review) | Present; [`reports.py`](throughline/reports.py), **Reports** tab, analyst role | Confirm `python3 -m unittest tests.test_reports` passes all twelve broken cases, that the cross-phase `Phase4` rows pass, that an approved version's fingerprint survives backup and restore, and that no report claims a cause, a health score or a labor saving. |
| [Phase 4.5 reusable engagement analysis](business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis) | Present; fictional consulting firm and two services clients; [Phase 4.5 guide](docs/phase-4.5/README.md) | Confirm `python3 -m unittest tests.test_engagements` passes with every broken case; both clients match the [hand-worked answers](synthetic/services/expected-results.md); an unassigned, revoked or finished engagement is refused like a missing one; methods hold no client data; a briefing stays within one page and shows no unreviewed recommendation; approved reports never change; an incident cannot close before the client is recorded as informed; an earlier check keeps the rule version it was made under; and the [founder's four answers](business/decision-log.md#2026-12-21--phase-45-policy-answers) match the settings in `synthetic/`. |
| [Engagement scope](business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view) | Present; fictional; **Scope and goals** in each engagement; [`scope.py`](throughline/scope.py) | [`packages.py`](throughline/packages.py) and [`consulting.json`](packages/consulting.json) hold the packages. Confirm `python3 -m unittest tests.test_scope tests.test_packages` passes: a package file with a price, a client name or a line without evidence is refused, new packages never change a signed page, a request shows the package that covers it, a kickoff page counts only with both sign-offs, the client's included and excluded words are both recorded, a new request is never sorted by the software, an extra stays not agreed until answered, records cannot be edited, unrecorded hours are not zero, an unassigned consultant is refused and a finished engagement is read-only. Compare the [worked example](docs/phase-4.5/README.md#9-scope-and-goals). Word and PDF intake is planned only. |
| Pre-release check and releases | Present; `python3 -m throughline release`; copies to `build/release/`, ignored by Git | Confirm the full tests, documentation checks and three backtests pass before a release is installed, a failed check leaves the running server alone and writes a device-only report to `releases/`, and the keep-alive restarts only a server it started. No option skips a check. |
| [Interactive workspace and local server](docs/local-workspace.md) | Present; loopback only; fictional organizations, users and records | Check settings validation, password hashing, lockout, two-step codes, temporary-password change, saved assignments after restart, each role's scopes, the same scope code in another organization, refused input and the R01 known answer. Practice accounts only. Dashboard queries open each organization's own file read-only with attaching other files refused; employee scopes inside an organization are enforced by the application. Governed by the [platform development rule](platform-rule.md). |
| Local accounts database | Present; `build/throughline/accounts.sqlite`, ignored by Git | Holds organizations, users, assignments, salted password hashes and an append-only audit trail. Seed with `python3 -m throughline accounts seed`; temporary passwords go to `build/throughline/practice-logins.md` on this computer only. Never copy it into the project, a prompt or a handoff. |
| [Keep-alive](docs/local-workspace.md#keep-the-workspace-running) | Present; this computer only; optional login agent on macOS | Run `python3 -m throughline keepalive status`. Confirm the server restarts after a crash, a port that stops answering is reported after 3 failed checks, another program is never stopped and records stay in `build/throughline/issues/uptime/`. Remove the login agent with `python3 -m throughline keepalive uninstall`. |
| Auto-test runner and issue reports | Present; reports stay on this device | Run `python3 -m throughline autotest`. Confirm a deliberately failing check is reported, the report names the current commit and nothing is sent off the device. |
| Documentation checker | Present; checks selected links, structure and facts | Run it, inspect its scope and supplement it with human review. |
| PDF publication renderers | Present; macOS/Swift tools | Rebuild from Markdown and verify page text, counts, links and layout. |
| OpenCode development assistant | Hosted; founder-approved for project code, documentation and fictional data only | Check prompt and attachments before sending. Never include client records, interviews, private reports, credentials or analysis. |
| Authorized client-source importer | Proposed; not implemented | Requires written permission, least privilege, approved fields, complete reconciliation, retention and deletion controls. |
| Local AI for internal client analysis | Required design direction; not implemented | Requires separate client permission, approved device, external-network isolation, non-identifying aggregates, analyst review and manual fallback. |
| Subscriber platform or live client workspace | Planned after pilot validation; not implemented here | Do not imply authentication, isolation, reporting, storage or delivery exists until built and independently tested. |

Do not treat an external data API, cloud AI API and hosted coding assistant as the same interface. Each has a separate purpose, data classification, approval and control.

## 4. Change-control procedure

### A. Register the request

Write down:

- The exact requested change, who requested it and the business decision it serves.
- The previous approved state and the new requested state.
- The founder decision that authorizes it, or the unanswered question requiring approval.
- The affected business, systems, data classes, user roles, interfaces, calculations, fees and publications.
- The tests or evidence that will demonstrate the change is correctly applied.

For a new business decision, update the decision log first. Do not silently convert a proposal, source idea or interview statement into policy.

### B. Inventory and trace dependencies

Enumerate **every project Markdown file recursively**, including new files, nested directories, this file and `AGENTS.md`. Also inspect affected non-Markdown project files. Exclude `.git`, dependencies, caches, virtual environments and all private/client-data locations. Never read or copy private data as part of the inventory.

For each shared fact, trace its path through:

`decision/source → business brief and pricing → feature/KPI definitions → architecture and access rules → implementation/settings → tests/examples → stakeholder Markdown → generated PDF`

Not every change affects every stage. Mark each stage affected or not affected and give a reason; do not omit a stage by habit.

### C. Assess impact and risk

Review at least the following:

- Audience, asset types, workflow and engagement scope.
- Fee, included work, founder capacity and delivery costs.
- KPI names, formula, numerator, denominator, units, source, cadence, cutoff and missing data.
- Data categories, identifiability, permissions, retention, deletion and audience visibility.
- Cloud API destination and inputs; local AI inputs and isolation; source-import credentials and read-only scope.
- Report claims, ROI assumptions, causality limits and whether the result is an idea, proposal, test or measured outcome.
- Code, configuration, paths, OpenCode instructions, links, diagrams, PDF layout and machine portability.

If a change adds a data type, recipient, integration, workflow, automation or cost beyond an approved scope, pause for founder approval and, where applicable, client authorization.

### D. Propagate from the authority

Edit the authoritative decision/source first, then update all dependent files in the same change. Preserve meaningful history with an explicit “superseded” label and link. Keep audience-specific detail, but do not let an executive summary, architecture, README or learning example contradict the decision.

The current cross-document contract is:

- Apply the [value proposition decision](business/decision-log.md#2026-12-22--value-proposition-and-customer-validation). Check that the fictional consulting comparison separates the purchase from later requests, the kickoff distinguishes delivery from outcome, and the [validation plan](business/validation-plan.md) treats targets as estimates within 30 combined weekly hours.

- Active outreach only to micro and small management consulting and professional services firms through relationships, referrals and consulting partnerships. The only exception is the [Family Health Center of Worcester page](business/decision-log.md#2026-12-25--family-health-center-of-worcester-page), for that center only: no figures, no patient information and its own invitation.
- Free discovery, one combined founder hour maximum for free readiness work, then a paid fixed-scope Blind Spot Review. Verify inclusions, change terms, evidence and separate publication consent.
- Route the [quick introduction](business/at-a-glance.md), Executive Summary, Company Overview, infographic, consulting overview, sample kickoff page, analyst guide or draft IT guide by audience. Client-facing PDFs print the month instead of a revision number and status ([decision](business/decision-log.md#2026-12-22--pdf-update-stronger-value-clearer-audiences)). Check the single discovery invitation, fictional figures and absence of public prices. Keep the Technical Background for IT readers only. The founder's interview script stays outside this project. Property pilot terms and publication are retired; retain the fictional controls below.
- The ingestion exercise accepts only the three prepared fictional cutoffs in the pinned standard or office layout. It maps them to shared definitions, keeps an append-oriented local history, and rebuilds dated reports from each accepted cutoff. It does not retrieve or authorize client data, prove tamper resistance, or change the pilot offer.
- Phase 3 intake reads exports only from each organization's local intake folder and translates them through a client mapping that holds no business rules. A delivery is accepted or held whole; a blank is never zero; accepted history is never silently replaced by a resubmission. The size, freshness, order and resubmission limits are founder policy ([intake limits](business/decision-log.md#2026-12-21--phase-3-intake-limits)); change them only with a new decision.
- Every feature follows the [agent rule](agent-rule.md): a registered identifier, its own specification, cross-phase tests and a permanent lifecycle. Specifications never grant permission. `python3 -m throughline capabilities check` runs in the documentation check, the auto-test and the release.
- KPI monitoring reads only verified dated reports and records alerts in the organization's own folder. It never treats unknown as zero, never uses a threshold as a target and never sends a notification. Resolving an alert does not show that the outcome improved.
- Reporting automation checks staged reports before updating the local timeline. Confirm that a failed run leaves the prior timeline usable, that a retry adds no duplicates and that only the fictional property firm's admin can start or inspect the workflow in the browser. Operator software checks and issue reports are separate.
- Maintenance is the base measure set. Occupancy/leasing, turnover, rent collection and resident satisfaction are conditional additions only when existing records are authorized, reliable, reconciled, safe to aggregate and within the agreed effort.
- Rent collection may use property-level rent-due and rent-collected totals only. No transaction ledger, tenant balance, account number, payment history or unit-level delinquency enters the pilot report.
- No personal identifiers, free text, photos, individual survey responses or unsafe small groups enter reports or AI inputs.
- Show counts and coverage. Keep property types, unit and area denominators, reporting periods and audiences separate. Mark unknown values unknown.
- Use vendor sources only to generate measure ideas. They do not set targets, prove demand or establish results.
- Cloud APIs are for approved external tasks with cleared material. Local AI is for approved internal analysis only. The hosted development assistant may receive project code, documentation and fictional data only.
- An analyst verifies every result and can complete internal work manually. [Return on investment (ROI)](business/kpi-register.md#evaluating-the-return-on-a-change) uses verified benefit and incremental cost for the same period. Report ROI as unknown if benefit, attribution or cost is unknown, or incremental cost is zero. Never promise a return. A before-and-after comparison alone does not establish cause.

If the founder changes any item above, update this contract and its source documents in the same change.

## 5. Verification gates

The change is ready for handoff only after all applicable gates pass:

1. **Authority:** The change is supported by a current founder decision or clearly marked as a proposal. Buyer acceptance and client permission are not assumed.
2. **Completeness:** Every Markdown file was inventoried; each affected path was updated; old wording, broken links and contradictory values were searched across the full tree.
3. **Data and access:** Every new input and output has an owner, purpose, scope, permission, storage and deletion rule. Client data do not enter project files, instructions or hosted development prompts.
4. **Measures and economics:** Recalculate examples independently. Verify denominators, periods, units, unknown cases, costs and ROI arithmetic. Label benefit assumptions and attribution limits.
5. **AI and interfaces:** Test the correct route for each task. Cloud requests contain only cleared external material; internal local AI cannot reach outside services or source credentials; imports are read-only and reconciled. A failed model never triggers cloud fallback for internal work.
6. **Current status:** Tests and documents distinguish what runs today from planned and conditional capabilities.
7. **Publications:** Rebuild affected PDFs from Markdown; run the PDF checker; inspect layout, page counts, links, contents navigation, diagrams, contact details and KPI/ROI wording.
8. **Handoff:** Run the commands below, inspect the complete diff, record the tested environment and unresolved exceptions, and commit verified in-scope changes locally. Push only when explicitly requested.

## 6. Required project checks

From the project root:

```sh
python3 scripts/check_docs.py
python3 scripts/pilot_example.py
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline prepare --replace
python3 -m throughline ingest
python3 -m throughline history
python3 -m throughline check-history
python3 -m throughline automate
python3 -m throughline automate --status
python3 -m throughline monitor
python3 -m throughline monitor --status
python3 -m throughline.validation
python3 -m throughline.recovery
python3 -m throughline.backup
python3 -m throughline intake prepare
python3 -m throughline run
python3 -m throughline intake status
python3 -m throughline keepalive status
python3 -m unittest discover -s tests -v
python3 -m throughline autotest
git diff --check
sh scripts/pdf.sh --check
```

After changing publication sources, render affected PDFs first:

```sh
sh scripts/pdf.sh
sh scripts/pdf.sh --check
```

Use `py -3` instead of `python3` on Windows. The [backend decision](business/decision-log.md#2026-12-20--fictional-property-reporting-backend) covers fictional inputs only. `demo` regenerates the base `build/throughline/` report; `check` compares saved files with a fresh build. `prepare --replace` recreates the three fixed fictional deliveries, `ingest` adds them in order to the separate local history database, and `check-history` checks its contents, original files and dated reports. Inspect the history timeline, compare `python3 -m throughline review R01 --as-of 2026-09-28` with the worked answer and check retry, failure, withheld and unknown cases. `autotest` repeats these checks, then tests the [local workspace](docs/local-workspace.md) live, including each role's access, and writes its report to `build/throughline/issues/`. Start `python3 -m throughline serve` and sign in as each fictional role at least once after a front-end change. Repeatability alone cannot establish a correct calculation.

After the manual history commands expect `automate` to print three passing backtests, verify three reports and add zero deliveries. Compare `--status` with the admin view. Use an [isolated failure and retry](docs/property-backend.md#practice-a-failure-and-retry) to check the prior report, stored totals and recovery message without changing the usual inbox. Then expect `monitor` to pass three backtests and add no alert or evidence on a repeat, and `monitor --status` to list the six fictional alerts shown in the Alert Center. `validation` must report every hand answer matched and no defect; `recovery` must refuse the damaged restore and report everything preserved; `backup` must leave out the login file, refuse a damaged backup and restore a matching copy. On this workspace `run` must report each practice delivery as already accepted and add nothing; held deliveries must name what to fix. Install new code with `python3 -m throughline release` only after the checks above, and follow the [release procedure](docs/phase-2.5/release-procedure.md) for every important change.

The PDF renderer requires macOS and the repository's Apple toolchain. The automated documentation checker covers selected links, project controls and fictional formula examples; it does not verify every claim, external website, client authorization, privacy control, AI isolation or visual readability. Record manual checks as well.

## 7. Exceptions, evidence and sign-off

Maintain a short change record in the handoff or commit description:

| Field | Record |
|---|---|
| Decision/source | Link to the founder decision and authoritative business document. |
| Impact | Markdown inventory; systems, interfaces, settings, code and PDFs affected. |
| Evidence | Commands, calculated examples, visual/PDF checks and environment tested. |
| Reviewer | Person who checked the work and any independent review performed. |
| Exceptions | Conflicts, untested platforms, unverified assumptions or remaining approvals. |
| Release state | Local commit ID; whether the working tree is clean; push status. |

If a gate fails, mark the change **not verified**, explain why, and do not describe the affected system or report as ready. Only the founder can accept a business risk or approve a scope change. Client data-use permissions must come from the client through its approved process.
