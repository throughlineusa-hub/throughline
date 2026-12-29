# ThroughLine | Learning log

## 2026-12-28 — Operational Stages 0–7, Tier 1 Calibration Ledger, sensitivity-tiered routing, and Stage A Sandbox MCP

1. **Build history vs. operational order.** ThroughLine's prototype was built in chronological sprints (reporting in Phase 1, monitoring in Phase 2, messy intake in Phase 3), which made the old phase numbering read backwards. Under the [Operational Stage 0-7 lifecycle](../agents/agent-lifecycle.md), **Stage 0 (Governance/Policy)** and **Stage 1 (Data Intake, Screening & Organization)** always run *first*—because bad or unscreened data would poison every downstream metric, alert, and forecast.
2. **How ThroughLine learns from itself safely (fictional Tier 1 prototype built).** In the [Continuous Learning Engine](../agents/analytics/continuous-learning-agent.md) (`TL-ANL-008`, `python3 -m throughline learn demo`), an always-on **Calibration Ledger** (`calibration.sqlite` with SQLite `BEFORE UPDATE`/`BEFORE DELETE` immutability triggers) continuously compares prior forecasts and early-warning signals against newly verified Stage 2 records across any cadence. Statistical period guardrails (`GuardrailConfig`) are configurable per client (so a younger business with 4 months of data can still get clearly labeled provisional signals), while every rule or model promotion requires explicit human approval (`CP-PUB-001`) and three disposable backtests so earlier reports never drift.
3. **Why Google Workspace / OneDrive isolation differs from cross-client model training.** Cloud drives like Google Workspace and Microsoft OneDrive keep each company in its own tenant—Client B never sees Client A's spreadsheet. By contrast, training a *shared* AI model's weights on Client A's operational records can memorize and leak pricing, margins, or client details into Client B's outputs and violate end-client NDAs (`CP-AUTH-001`). Under the approved [sensitivity-tiered AI routing decision](../business/decision-log.md#2026-12-28--sensitivity-tiered-ai-routing-continuous-learning-engine-prototype-and-fictional-sandbox-mcp-adapter), High-Sensitivity/Regulated data stays strictly on local AI servers while Standard-Sensitivity small-business data may opt into a single-tenant, zero-data-retention / no-vendor-training enterprise cloud AI endpoint with explicit written consent—and cross-client learning stays strictly in data-free Methodology Templates (`TL-CON-007`).
4. **Testing MCP without opening a network port (Stage A Sandbox).** Running `python3 -m throughline mcp-sandbox` exercises the exact JSON-RPC 2.0 MCP protocol frames (`initialize`, `tools/list`, `resources/read`, `tools/call`) **in-process on fictional data** behind `TL-GOV-006` and `capabilities.Gateway`, proving that forged identities, wrong-client requests, operator client-row reads, PII arguments, consumer cloud routes, and over-budget sessions all fail closed before any live network transport is ever built ([MCP scope requirements](../agents/mcp-scope-requirements.md)).

## 2026-12-27 — Which numbers can we add?

**Fictional:** In the [board example](../docs/prototypes/ask-throughline-guide.md#print-and-verify), add 3, 1 and 2 missing decisions and divide by 8 + 8 + 8 requests: 6/24 = 25%. September also happens to be 25%, but covers only eight requests. A full-quarter gross margin would require all three months of revenue and direct costs. Show the September value as quarter-end instead.

The dates below mark the original lessons. Practice cases were updated December 20, 2026 for small businesses, with property management examples. Use fictional records only.

## 2026-12-17 — Reading project instructions

Open [AGENTS.md](../AGENTS.md). The title names the document, section headings group related rules and bullets describe individual actions.

```md
## 2. Teach while working

- Explain a new term or unfamiliar syntax briefly when it first appears. Use a ThroughLine example.
```

`##` starts a section. The `2.` is part of its name. The `-` starts a bullet. In preview mode the heading appears larger and the dash becomes a bullet.

**Try it:** Find the section on reports. In the [fictional rental example](../synthetic/expected-results.md#trace-the-numbers), W1 took eight hours to close. How much time passed between assignment and the first visit? Compare the first assignment at 10 a.m. and first visit at 2 p.m. with the full 8 a.m. to 4 p.m. interval. Four of eight hours is 50%.

## 2026-12-17 — Instructions and settings

`AGENTS.md` explains how to work with you. `opencode.jsonc` sets the development model and names the business documents, the [verification rule](../verify.md) and the [platform development rule](../platform-rule.md) OpenCode should load. Changing the teaching style belongs in the first file; changing the default model belongs in the second.

## 2026-12-17 — Choosing a stakeholder document

Use [ThroughLine at a glance](../business/at-a-glance.md) for introductions. **Fictional exercise:** Verify its rounded dollars per hundred from the [hand calculations](../synthetic/services/expected-results.md): January 45.42% rounds to $45 and June 33.39% to $33. These are amounts after delivery costs, not net profit.

**Fictional exercise:** A client buys a margin review and expects a forecast. Fill in the [scope card](../business/engagement-kit.md) and ask a second reader to describe the deliverable. A wrong total needs correction; a new forecast needs agreement.

**Try it:** Which document belongs in a first conversation about maintenance follow-up? Which one quotes the fee? A proposal states what the team would test. A future report on whether the change helped would require measured results.

## 2026-12-17 — Checking a calculation before trusting an AI draft

**Fictional example.** A draft says, “The share of rental repairs missing a visit time went up.” The [technical report](../business/technical-background.md#what-the-maintenance-log-shows) shows two missing times among ten closed repairs, then three among twenty.

**Try it:** Calculate each share. The count rose by one. The share fell from 20% to 15%, a decrease of five percentage points. Reject the draft. The records also cannot show whether the visits happened without being logged.

## 2026-12-18 — Testing a report against the client’s decision

**Fictional example.** A rental manager wants to know how long assigned work waits for a first visit. One repair has an assignment and a completion but no visit time. Its assignment-to-visit interval is unknown. A zero would mean a visit happened immediately.

**Try it:** Add a fictional noon visit to a 9 a.m. assignment. The interval is now three hours. Would a noon appointment alone establish arrival? No. Confirm the meaning of each field with the coordinator.

## 2026-12-18 — From an interview to a first test

The interview guide used then ([since removed](../business/decision-log.md#2026-12-22--pdf-update-stronger-value-clearer-audiences)) starts with what the business does, whom it serves and how a request moves through the team. Ask where the person fits into that work, then explore one recent decision before suggesting a solution.

**Fictional practice case.** A board wants a chart of common-area repairs. Ask, “When did you last decide which repairs to review? What did you know at that point?” If the agenda closes on Monday and the report arrives Tuesday, even an accurate chart may be too late.

**Try it:** Use fictional requests to compare what the board could have known on Monday with what became clear later. Would an earlier summary have changed the agenda? If not, ask what else mattered.

## 2026-12-18 — Checking a published report

The contact address appears twice in a PDF: as visible text and as the destination of a clickable email link. Our [PDF renderers](../scripts/pdf/README.md) use the Markdown contact line for both. The [decision log](../business/decision-log.md) explains why the team keeps these tools with the reports.

**Try it:** Run `sh scripts/pdf.sh --check product` from the project folder. Open the [Company Overview](../business/ThroughLine-Company-Overview.pdf) and click the address on page 2. Check the recipient in the draft, then close it without sending.

## 2026-12-19 — Counting requests instead of assignments

**Fictional example.** The [technical report](../business/technical-background.md#a-test-that-catches-the-wrong-denominator) counts three closed rental requests. One lacks a visit time. Counting the second assignment for W1 as another request would turn 1 of 3 (33.3%) into 1 of 4 (25%).

**Try it:** In the [event log](../synthetic/work-orders.csv), follow W1 in both groups. Which fields keep the two requests separate? Compare the [hand calculations](../synthetic/expected-results.md) with the [KPI definitions](../business/kpi-register.md). W2 in the rental group has no visit time; W2 in the condo group has a zero-hour response. Missing and zero answer different questions.

## 2026-12-19 — Moving the project to another machine

**Try it:** Follow the [machine guide](../docs/running-on-different-machines.md) to transfer a saved revision. Run the example in a folder whose name contains spaces. Compare the version, platform and both groups' completion times. The scripts find the input files relative to their own location, so your colleague does not have to copy your folder name. The PDF tool is less portable because it uses Mac-only libraries.

## 2026-12-20 — Separating external and internal AI work

The [hybrid design](../business/mvp-skeleton.md#hybrid-model) gives external and internal work different rules. A cloud API may serve an approved public task, such as drafting a public FAQ from cleared text. A read-only importer may retrieve approved events. A local AI model may draft an internal sentence from verified totals. Only the importer needs source access. Neither AI route receives individual rows or credentials.

**Fictional exercise.** Split the [36 sample rows](../synthetic/expected-results.md#future-client-import-and-local-ai-checks) into two pages. One has 19 rental rows, the other 17 condo rows. If page two never arrives, can the report say “zero condo requests”? No. Hold the missing scope and reconcile the source before reporting. If both pages arrive and the local model stops, can the analyst finish? Yes, using verified calculations and manual wording.

**Two-Mac review.** One founder checks the counts and the other checks the explanation. Then swap roles. Both should reproduce 10 rental hours and 19 condo hours as the fictional median completion times. Wording may differ. Compare time spent checking and correcting each draft with writing it manually.

## 2026-12-20 — Property types and denominators

**Fictional example.** A rental property has 48 homes: 44 occupied, 2 vacant and 2 with unknown status. The [KPI register](../business/kpi-register.md) uses the known-status base, so occupancy is 44 ÷ 46 = 95.7%, with coverage shown as 46 of 48 homes. Vendor sources suggest measure ideas only; they do not set targets or prove customer demand.

**Try it:** Calculate 44 ÷ 48. Why is that wrong here? It treats unknown homes as vacant. Now try commercial space: 7,200 of 8,000 square feet with known status is leased, or 90%; another 500 square feet remains unknown. Do not mix the commercial area rate with the rental unit rate. Check the [formula examples](../synthetic/expected-results.md#property-kpi-formula-checks-fictional) for collections, satisfaction and ROI arithmetic.

Property-level collection may use authorized aggregate rent due and rent collected, not tenant ledger entries. A resident-satisfaction mean needs its response count and a safe group size. Without permission, reliable totals or a safe denominator, report the measure as unavailable.

**Fictional ROI check.** A change costs an extra $1,200. The firm verifies $3,600 in benefit from that change over the same period. Using the [return on investment formula](../business/kpi-register.md#evaluating-the-return-on-a-change), the net benefit is $2,400 and the return is 200%. What if the firm only observed a $3,600 improvement after the change? Without evidence linking the two, ROI is unknown.

## 2026-12-20 — From Python and SQL to a decision

**Fictional exercise.** Run the [property review](../docs/property-backend.md). Before reading the answer, predict what should happen if a repair has two assignments, a visit is exported twice or a closure falls exactly at Monday midnight.

1. **Python:** Find `yield "assigned"` in the [generator](../throughline/sample.py). `yield` produces one event and lets the function resume at the next step. A reassignment is a second event, not another request. Compare `_unique_events` in the [loader](../throughline/database.py): an identical copy with the same event key is removed.
2. **SQL:** Try the [read-only query](../docs/property-backend.md#try-a-sql-query). Why is the sixth wait 2,276 minutes? In [the SQL](../throughline/sql/metrics.sql), `min` picks the earliest assignment. `occurred_at < cutoff` excludes the next Monday at midnight. Look for `count(seconds)` and `count(*)`: the first counts known waits; the second counts eligible requests, even with missing times.
3. **Data engineering:** Compare April’s `to_lease` rows for R01 with the [worked check](../synthetic/expected-results.md#fictional-backend-checks). The two 29-day leases share a row. What happens if you count each distinct duration only once? You get the wrong median. Joining those rows directly to monthly rent could also count the same rent several times.
4. **Review:** Tell the other founder what the R01 chart leaves out. An open request can have a long wait that is absent from a closed-work median. Name a question for the coordinator and one outcome you would monitor before recommending a change.

## 2026-12-20 — Map fictional exports and preserve history

The [historical exercise](../docs/property-backend.md#practice-file-ingestion-and-history) uses a second data pipeline. It simulates a standard export and an alternate office layout, maps both to the same fields, reconciles each full delivery and stores new fictional records with a reporting cutoff.

```sh
python3 -m throughline prepare
python3 -m throughline ingest
python3 -m throughline history
python3 -m throughline check-history
```

1. **Richard:** Read `import_history` in [history.sql](../throughline/sql/history.sql). Explain why the second cumulative export reports 5,578 event rows but only adds 239 events.
2. **Lloyd:** Compare the field and value conversions in [delivery.py](../throughline/delivery.py). Explain why we use cents as integers rather than floating-point dollars.
3. **Together:** Compare `review R01 --as-of 2026-09-28` and `review R01 --as-of 2026-10-05`. Rebuild both reports and verify the earlier cutoff does not change.

The test suite also removes a source file, tries a skipped cutoff, retries an accepted delivery and checks that a failed operation leaves previous data intact. These controls cover only the fictional exercise, not permissions, file security or production data retention.

## 2026-12-20 — Roles, a local server and automated issue reports

The [interactive workspace](../docs/local-workspace.md) puts the fictional backend behind a local server. ThroughLine's users are organizations with admins and employees, so the server decides what each person may see before any data leaves it.

```sh
python3 -m throughline serve
python3 -m throughline autotest
```

1. **Richard:** Sign in as the rental coordinator and then the leasing employee at the second firm. Both have "R01" in their assignments. Explain why only one sees data, and connect it to the architecture note about combining codes across portfolios.
2. **Lloyd:** Read `allowed()` in [access.py](../throughline/access.py) and `restrict()` in [server.py](../throughline/server.py). Find where a hidden scope is removed before the response is written, not just hidden on the page.
3. **Together:** Break something on purpose, such as changing the expected R01 median in [autotest.py](../throughline/autotest.py) to 38. Run `autotest`, open `build/throughline/issues/latest.md`, read the issue and the command to reproduce it, then undo the change and run it again.

A green report says the listed checks passed. It does not prove the sign-in is secure or that the server is ready for a network or client data.

## 2026-12-20 — Passwords, two-step codes and one file per organization

The [password and isolation decision](../business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases) replaced the practice user picker with real sign-in. See [accounts.py](../throughline/accounts.py) and the [workspace guide](../docs/local-workspace.md#sign-in-and-accounts).

1. **Richard:** Run `python3 -m throughline accounts list`, then sign in as `org1.admin`, add an employee and read the **Recent activity** table. Which actions does the audit trail record, and which would a board want for a review?
2. **Lloyd:** In `accounts.py`, find why a failed password is counted *after* the transaction commits. Then open `accounts.sqlite` with `sqlite3` and try `DELETE FROM audit_log;` to see the trigger refuse it.
3. **Together:** Turn on two-step sign-in for one account with an authenticator app. Try the same code twice and explain why the second attempt fails.

The auto-test found a real bug while this was built: the lockout counter was rolled back with the refused sign-in, so accounts never locked. A check that fails on purpose is how we know a control works.

## 2026-12-20 — One reporting run, three deliveries

**Fictional exercise.** Both founders should be able to answer: Did the newest reports pass, and if they failed what can I still review? Try the [isolated recovery drill](../docs/property-backend.md#practice-a-failure-and-retry), then swap roles.

1. **Richard, trace Python.** In [`automation.py`](../throughline/automation.py), follow `if history.ingest(folder, day)`. Python enters that block only if the importer added a delivery. How can a retry verify three reports while adding zero? Why is `prepare` separate?
2. **Lloyd, trace SQL.** After running `automate`, type `python3` in Terminal. Paste the block below. `GROUP BY` makes one result row per status. `count(*)` counts attempts, `sum(added)` counts newly accepted deliveries and `avg` skips unknown durations. Compare with **Automation Center → Run history**. The query reads all local attempts; the screen shows the latest 50.

```python
from contextlib import closing
from throughline import config, results

with closing(results.reader(config.load().data / "automation.sqlite")) as db:
    for row in db.execute("""
        SELECT status, count(*), sum(added), round(avg(duration_ms) / 1000, 2)
        FROM automation_runs GROUP BY status ORDER BY status
    """):
        print(tuple(row))

```

3. **Together, verify value.** Start with identical prepared inputs and matching archive states. Compare `ingest`, `history`, `check-history` and the [worked checks](../synthetic/expected-results.md#fictional-automation-checks) with `automate`. In both trials include the same analyst review and any corrections or retries. Record active minutes and unattended waiting separately. Subtract automated-path active minutes from manual-path active minutes; keep initial setup separate. A two-second run alone tells us nothing about staff time saved or client benefit.

## 2026-12-21 — Three backtests and a workspace that stays up

The [backtest and keep-alive decision](../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up) added a standing [automation rule](../automation-rule.md) and a [keep-alive](../docs/local-workspace.md#keep-the-workspace-running).

1. **Richard:** In the Automation Center, choose **Run now** and open **Details** for the new run. Which backtest would catch a delivery file that was edited after it was loaded, and which would catch a run that adds the same records twice? Compare your answer with the table in the rule.
2. **Lloyd:** In [`automation.py`](../throughline/automation.py), find `_backtest`. Why does backtest 2 start from a *copy* of the saved history rather than the real one, and why does the live run compare its reports with the backtested ones before it publishes?
3. **Together:** Run `python3 -m throughline keepalive status`. Then, in [`keepalive.py`](../throughline/keepalive.py), find why the keep-alive waits for 3 failed checks before calling an outage, and why it never stops a server it did not start.

While this was built, the backtests changed one existing test on purpose: a damaged report used to fail *after* two deliveries were added to the real archive. Now the first backtest catches it and the real archive does not change at all.

## 2026-12-21 — From verified numbers to alerts worth reading

The [Phase 2 decision](../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) added rules-based KPI monitoring and the [Alert Center](../docs/local-workspace.md#alert-center). It answers one question a manager asks every week: which measures need a closer look, which are held because data is missing, and which need nothing?

**New ideas, with ThroughLine examples.**
- **A registry of rules.** In [`monitoring.py`](../throughline/monitoring.py), `@provider("monthly")` and `@method("monthly_range")` are *decorators*: a line above a function that files it in a dictionary under a name. The rule file names a provider (where the numbers come from) and a method (how to compare them), so a new industry can add a measure by adding a rule and, at most, one small function, without rewriting the engine.
- **Unknown is not zero.** Python's `None` marks a withheld or unknown period. The engine never does arithmetic on it; it holds the comparison and says why. Try it: R02's July rent collection is `None`, and the alert reads "unknown for Jul 2026", not 0%.
- **One transaction.** `BEGIN IMMEDIATE` … `COMMIT` in [`alerts.py`](../throughline/alerts.py) makes every cutoff's update land together or not at all. The interrupted-run test cuts the power part-way through and checks that `alerts.sqlite` is byte for byte unchanged.
- **Idempotent and append-only.** A `UNIQUE` key (`rule|scope|subject|kind`) stops duplicate alerts, and SQL triggers in [`alerts.sql`](../throughline/sql/alerts.sql) refuse edits to evidence and the audit trail.

1. **Richard:** Open R01's alert and read its evidence before the hypotheses. Which measure would you review next week to tell a scheduling delay from late visit logging? Then open the make-ready alert, which is *not detected* at the latest cutoff. What would you need before telling a board it improved?
2. **Lloyd:** In `separated_periods`, find the line that decides "sustained". Change `min_gap` for the first-visit rule on **Alerts → Rules** to 25 hours, run monitoring and explain why R01 is no longer raised but its earlier evidence is still there. Then reset the rule.
3. **Together:** Run `python3 -m throughline monitor --status`, then compare the time from detection to your first review in **Monitoring runs → Work measures** with how long the same check takes by hand from the Maintenance tab. Record both, as process times, never as one person's speed.

While this was built, the new tests caught two real problems: alerts for missing data had no hypotheses at all, and a wording change in the code would have stopped every later run because earlier evidence could no longer be reproduced. The engine now carries a version, so earlier evidence stays under the version that produced it.

## 2026-12-21 — Trust you can check: verification, independent answers and recovery

The [Phase 2.5 decision](../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) asked whether a buyer could check a finding before acting on it. The [Phase 2.5 checklist](../docs/phase-2.5/README.md) and [integrity assessment](../docs/phase-2.5/integrity-assessment.md) record what changed.

**What we learned while building it.**
- **Consistent is not correct.** Every Phase 2 run gave the same answer, yet the threshold rule missed a fall of exactly 0.6 points, because the computer stored 94.0 − 94.6 as −0.5999. Only an answer worked out by hand exposed it. Try it: type `python3` and run `94.0 - 94.6`.
- **Silence must be recorded.** A property with no rent totals at all produced no check, which looked like "nothing to report". Now it says what is missing.
- **A rule can be right and still miss things.** Twenty-three business scenarios agree with the written rules, but four show limitations (slow slides, seasons, one extreme month, faster closures hiding growing backlogs). Those go to the founder as proposals; the code does not change its own rules.

1. **Richard:** Run `python3 -m throughline.validation` and read the RULE LIMITATION line. Four earlier limitations were fixed by your December 21 rule changes; one remains (a slide interrupted by one better month). Would you want it flagged, and how many better months should still count as a slide?
2. **Lloyd:** Open [`validation.py`](../throughline/validation.py) and find `check_calculations`. Work the first-visit median and P90 for the eight requests by hand using the [walkthrough](../docs/phase-2.5/calculation-walkthrough.md), then compare.
3. **Together:** Run `python3 -m throughline.recovery`. Which human decisions does it prove survived the restore, and what would be lost if the Mac failed an hour after the last copy?

## 2026-12-21 — Rules that look further, and a backup you can trust

The founder approved [four rule changes](../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) and an [on-demand backup](../business/decision-log.md#2026-12-21--on-demand-verified-backup).

- **Change the rule, then the answers, then the version.** The hand answers were rewritten before trusting the new rules, and the engine version was raised so evidence recorded under the old rules still replays under its own version. During the work a wording change made without a version bump was stopped by backtest 2: "evidence recorded earlier would change". That is the safeguard doing its job.
- **A copy is not a backup until it is checked.** The backup command rebuilds every dated report from the copy and records a fingerprint of every file, so a damaged backup is refused rather than restored.

1. **Richard:** Run `python3 -m throughline.validation` and find "A slide interrupted by one better month". Should one better month still count as a slide?
2. **Lloyd:** Run `python3 -m throughline.backup`, then read `backup-manifest.json` in a real backup. Which files are left out, and why?

## 2026-12-21 — Messy exports in, verified reports out

The [Phase 3 decision](../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) asked whether ThroughLine could take a small business's own exports safely. The [Phase 3 checklist](../docs/phase-3/README.md) walks through it.

- **Translate, then compare with an answer you already trust.** The three messy exports were built from the same fictional records as the pinned deliveries. After translation they must match the approved controls exactly. A wrong mapping, such as "On Site" and "Closed" swapped, still produces neat-looking reports; only the comparison with the approved records catches it.
- **All or nothing.** A delivery that fails one check is held whole. Loading the good weeks and skipping the bad ones would leave a report that looks complete but is not.
- **Repeat safely.** A fingerprint of the files decides whether a delivery was seen before, so dropping the same files twice does nothing. A run killed with the power-cut equivalent (`kill -9`) is marked interrupted, and the next run finishes it.
- **While building it,** the new orchestrator first broke two Phase 1 tests that stand in for internal functions. The fix kept the original Phase 1 calls unchanged rather than editing the tests.

1. **Richard:** Open a held delivery in **Runs**. Is the reason clear enough to forward to the client's office manager as written? What would you add?
2. **Lloyd:** Open [`FICTIONAL.json`](../synthetic/mappings/FICTIONAL.json) and add the alias `"Urgency"` for `priority`. Which test now fails, and why is that a business decision rather than a code fix?
3. **Together:** Review one delivery and record your minutes in the Deliveries table. Compare them with the 0.1 seconds intake needed. Which part of your review could a better reason message remove?

## 2026-12-21 — One better month, and why a rule change needs a quiet case

The founder [allowed one better month](../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide) in a slow slide.

- **Loosening a rule can raise alerts you did not intend.** The first version flagged the fictional R02 turnover, which swings between 3.6% and 6.5%: one month went "better" by 2.9 points and the total still rose. The hand-worked check (`known_answers`) stopped every monitoring run with "an unexpected operational alert appeared at the worked cutoff". The fix: a better month must be a small bump, less than the margin.
- **Every rule change needs a case that must stay quiet.** Two were added: two better months, and one big swing back.

1. **Richard:** Run `python3 -m throughline.validation` and read "A swing back is not a small bump". Would you call that property's occupancy a slide?
2. **Lloyd:** In **Alerts → Rules**, set `long_better` to 0 for occupancy and say which scenario would stop being detected. Then reset it.

## 2026-12-21 — Phase 3.5: one list of capabilities, and a test that found a gap

The founder [made every phase a permanent lifecycle](../business/decision-log.md#2026-12-21--phase-35-continuous-engineering-and-agent-ready-architecture) and asked for no isolated features.

- **A registry that checks itself.** `agents/registry.json` lists 26 capabilities. The check compares it with the code: every server route, Python module and command must belong to a capability. Adding a route without registering it now blocks a release.
- **Cross-phase tests find gaps unit tests miss.** The new test backed up a workspace after a Phase 3 run and restored it. The restored copy had forgotten which deliveries were accepted, because the Phase 2.5 backup predated Phase 3. Each piece worked alone; together they did not.
- **Documentation is not permission.** The specifications describe; the server decides. The gateway refuses a request that claims a role.

1. **Richard:** Open the [registry](../agents/agent-registry.md) and find what depends on Reporting history (TL-DATA-005). What would you check before changing it?
2. **Lloyd:** Follow the "break it on purpose" step in the [Phase 3.5 checklist](../docs/phase-3.5/README.md) and read the error.

## 2026-12-21 — Phase 4: a report that can be checked and cannot drift

The founder [authorized management reports with explicit approval](../business/decision-log.md#2026-12-21--phase-4-management-reporting-and-analyst-review).

- **A report arranges, it does not calculate.** Every figure is rebuilt from the verified report before review and approval. If one number differs, approval is refused.
- **Points are not percent.** 80% to 85% is +5 percentage points and a 6.25% relative increase. The report shows both and labels them.
- **A fingerprint makes silent edits visible.** Each saved version has a SHA-256 fingerprint. Changing the stored text outside the app makes the report refuse to open.

1. **Richard:** Generate the 2026-10-05 report, then explain to a board member why R02's July rent collection is "Insufficient information" rather than zero.
2. **Lloyd:** Read `test_broken_09` in [the report tests](../tests/test_reports.py) and add another causal phrase you would want refused.

## 2026-12-21 — Phase 4.5: two definitions of the same word

The founder [authorized reusable engagement analysis](../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis) for a fictional consulting firm.

- **Ask what a client's word includes.** Fictional Services Co. reports gross margin without subcontractors. Its own figure rose from 52.92% to 55.16% while the standard one fell from 45.42% to 33.39%. Both calculations are right; they answer different questions. The report shows both.
- **Improved is not the same as good enough.** September's 39.66% beat the expected 38% and still missed the client's 40% target.
- **A dip is not a fall.** An early version titled a chart "gross margin fell" for the second client, whose margin moved 0.08 points. The title now follows the verified check.
- **Test an upgrade on a copy of the real file.** The accounts upgrade passed on a new database and failed on a copy of the live one, because an earlier phase had stored a table name in quotation marks. It rolled back cleanly and now has a test for both histories.
- **A new rule does not rewrite an old answer.** When the founder approved the gross-margin settings, checks already recorded kept the version they were made under. Later checks use the new one.

1. **Richard:** Run the [demo walkthrough](../docs/phase-4.5/demo-walkthrough.md) once on your own and time it. Which sentence would the operating lead challenge first?
2. **Lloyd:** In [the engagement tests](../tests/test_engagements.py), find the case that refuses a method containing an amount. What other client detail could slip into a method?

## 2026-12-21 — Engagement scope: who decides what is extra?

The founder [approved a fictional kickoff page, tracker and goal view](../business/decision-log.md#2026-12-21--engagement-scope-kickoff-page-tracker-and-goal-view).

- **A state should say what is missing.** "Extra: not agreed yet" tells the partner what to do next. "Open" would not.
- **The last signed page wins.** A draft does not change what is tracked until both sides have signed it. This is the same idea as an approved report version.
- **A gap needs two known numbers.** 40% minus 39.66% is 0.34 points. The second client stated no target, so its gap is not established. It is not zero.
- **Send the wrong type on purpose.** A test sent a list where a deliverable number belongs, and the server failed instead of refusing. The fix is one line, and the test stays.

1. **Richard:** Open ENG-201 and decide what you would write back about the website request. Which line on the kickoff page supports you?
2. **Lloyd:** In [the scope tests](../tests/test_scope.py), find the test that proves the software never sorts a request.

## 2026-12-22 — Packages as data: ready for the next interview

The founder [asked for packages, coverage and hours](../business/decision-log.md#2026-12-22--packages-side-by-side-coverage-and-hours-on-extra-requests) on a foundation that interviews can change.

- **Separate what may change from what must not.** Package contents sit in one JSON file (a plain-text list a program can read). The rules, such as "a price is refused", sit in code with tests.
- **Say how you know.** Every line shows its basis. Today all ten say "Our assumption". The day an interview confirms one, its label changes, and nobody has to remember which were guesses.
- **Copy what was agreed.** A signed page carries its own copy of the packages. Editing the file next month cannot change what a client signed today.
- **Not recorded is not zero.** The first version showed 0 hours for an engagement where nobody had written any down. A partner would have read that as "no extra work".

1. **Richard:** Before the next interview, open **Packages** and pick the three lines you are least sure about. Ask about those.
2. **Lloyd:** In [the package tests](../tests/test_packages.py), find the case that changes the packages after a page is signed. What stays the same?

## 2026-12-27 — Why the latest period stays out of the baseline

**Fictional:** Earlier values 9, 10 and 11 average 10. The squared differences total 2; divide by 2 and take the square root to get σ = 1. Today's 8 is two standard deviations below average. Including it in the average would conceal part of the drop. In the [demo check](../docs/running-on-different-machines.md#tier-1-screening-and-risk-scoring), change `down` to `up`: z stays −2 but the move is now favorable. A color is a review prompt, not a cause.

## 2026-12-29 — Continuous Learning without copying one client into another

The founder [approved activating TCLE Phase 5 on fictional local data](../business/decision-log.md#2026-12-29--throughline-continuous-learning-engine-tcle-phase-5-local-fictional-activation) while keeping the 14 Intelligence Scorecard KPIs proposed/inactive until discovery interviews validate them.

- **Acceptance is not implementation, and improvement is not proof.** In the fictional `REC-0001` margin case (`33.39%` start → `38%` expected → `39.66%` actual vs `40%` goal), the expected result was `Met`, the client goal was `Not met` (0.34 percentage points short), and causation stayed `unproven_before_after`.
- **Three separate memories prevent leaks.** Think of Organizational Memory (`reports.sqlite`) as a locked client chart, Conversational Memory as an erasable session scratchpad, and Institutional Memory (`TL-CON-007`) as a peer-reviewed textbook scanned by `CP-AI-002` so no client name, ID, or dollar figure can ever enter shared lessons.
- **Controlled rollback preserves history.** Rolling back a methodology update (`2026-12-29.2` → `2026-12-29.1`) appends a `rolled_back` status event instead of erasing v2, so earlier reports remain reproducible.

1. **Verify it yourself:** Run `python3 -m unittest tests.test_tcle_scenarios -v` to watch all 14 fictional business scenarios—including `REC-0001`, failed regression blocks, `CP-AI-002` leak refusals, and cross-engagement `403` blocks—execute deterministically without AI.

## 2026-12-29 — Separating stable core logic from changeable `config/`

The founder [approved the MVP completion and stabilization plan](../business/decision-log.md#2026-12-29--mvp-completion-integration-and-stabilization) so onboarding a new client, export layout, guardrail window, or future MCP connector happens in version-controlled [`config/`](../config/platform.json) JSON files instead of editing core Python files.

- **Fail-closed configuration validation.** [`config_registry.py`](../throughline/config_registry.py) refuses to load if a config file weakens an invariant (for example, turning off `manual_fallback_required`, `loopback_only`, `require_three_backtests`, or `require_human_approval`, or referencing an unknown mapping or unsafe `data_folder`). Every validated bundle gets a SHA-256 digest shown in the operator's System Management Center.
- **Two fictional consulting firms, zero code edits.** `ORG-3` (Fictional Advisory Partners) and `ORG-4` (Fictional Beacon Consulting) run on the exact same Tier 1 services engine with completely different file formats (comma CSV vs. semicolon CSV), sheet names, account labels, and guardrail windows (6 months vs. 4 months).
- **Backup must grow with the platform.** Adding `learning_center/` and multi-org engagement folders to [`backup.py`](../throughline/backup.py) ensures a verified restore recovers every organization's ledgers, Calibration Ledger, and Institutional Memory—and refuses any tampered copy.

1. **Verify it yourself:** Run `python3 -m unittest tests.test_mvp_stage0_to_7 -v` to execute the full Operational Stage 0–7 MVP acceptance test across both fictional organizations with AI and MCP disabled.
