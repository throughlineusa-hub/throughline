# ThroughLine | Phase 3 testing checklist (Operational Stage 1: Data Intake, Screening & Organization + Stage 7 Release)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Even though built third chronologically, Build Phase 3 is **Stage 1 — Data Intake, Screening & Organization**, the **first execution step** of ThroughLine's operational pipeline (paired with Stage 0 Governance/Policy before it, and `release` in Stage 7). Why this stage comes first: ThroughLine must screen prohibited fields (`TL-GOV-006`), profile and organize messy client files through mappings, verify totals/grain/freshness, and quarantine bad deliveries whole *before* any modeling, monitoring, forecasting, or continuous learning runs. Recurring intake friction logged here also informs future client mapping and intake improvements without bypassing validation.

**Fictional practice exercise for Richard and Lloyd.** Can ThroughLine take a small business's messy exports safely and turn them into verified reports and alerts through one controlled, recoverable pipeline? This checklist tests the [Phase 3 decision](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) after the [Phase 2.5 checklist](../phase-2.5/README.md). Every organization, export and figure is fictional and everything runs on this Mac.

**New terms.**
- A **client mapping** is a file that translates one client's column names, codes, date formats and units into ThroughLine's standard records. It only translates; business rules stay in the [KPI register](../../business/kpi-register.md) and the monitoring rules. The fictional firm's mapping is [synthetic/mappings/FICTIONAL.json](../../synthetic/mappings/FICTIONAL.json).
- **Quarantine** means a delivery is held whole: nothing from it is loaded, and the files are kept with a note saying why and what to fix.
- An **idempotent** run gives the same result however many times it is repeated: the same delivery is never processed twice.
- A **resumable** run can be stopped part-way, for example by a power cut, and the next run finishes the job without losing or doubling anything.
- An **orchestrator** runs the stages in order (intake, validation, three backtests, reporting, monitoring, issue report) and records each one.
- A **release** is a copy of the code that passed the pre-release check. The workspace runs from the current release, so edits in the project folder do not reach it until they pass.

The [glossary](../../learning/glossary.md) has these and related terms.

## 1. The three messy exports

The fictional firm's three source systems each export differently. None of them uses ThroughLine's layout.

| Export | Layout | What intake must handle |
|---|---|---|
| Work orders, `fixdesk_workorders_YYYYMMDD.csv` | A title line, an "Exported:" date, a blank line, then the header; ends with "Rows: N" | US dates with AM/PM, codes such as "On Site", IDs such as FD-0001, exact duplicate rows. The October file renames and reorders columns ("Work Order", "Step", "Date/Time"). |
| Occupancy and leasing, `leasing_occupancy_YYYYMMDD.xlsx` | A workbook with About, Properties, Occupancy, Leasing and Cycles sheets | Months stored as spreadsheet date numbers, one row per lease-up or make-ready cycle, blank cells that mean unknown. |
| Rent collection, `rent_collection_YYYYMMDD.csv` | Semicolons; "Sep 2026" periods; amounts such as "$12,345.00" | Dollars converted to cents exactly; "n/a" kept as unknown, never zero. |

```sh
python3 -m throughline intake prepare
```

- [ ] This places three practice deliveries in `build/throughline/intake/incoming/`. They are separate from the pinned deliveries in `inbox/`.
- [ ] Each delivery maps to records identical to the approved fictional records for its cutoff. The test `tests/test_intake.py` checks this against the [history controls](../../synthetic/history-controls.json), which are the hand-checked answers.

## 2. Run the pipeline

Open [ThroughLine on this Mac](http://127.0.0.1:8765/) and sign in as `org1.admin`. Open **Runs** and select **Run the pipeline** ([screenshot](runs-tab.png)). Or, in Terminal:

```sh
python3 -m throughline run
```

- [ ] **On the workspace you use:** its three cutoffs were already loaded from the pinned deliveries. Expect each practice delivery to be **Already accepted**, with nothing loaded and no new alerts. That shows a delivery is recognized and never processed twice.
- [ ] **On a fresh fictional firm** (the tests and the auto-test do this): expect three deliveries accepted, three verified cutoffs, 108 monitoring checks and the same six alerts as the hand-worked answers. That includes R01's 37.93-hour median for the week of September 28.
- [ ] Select **Details** on a run. Each of the six stages shows its result, time and what happened, plus the code, mapping, rule and engine versions ([screenshot](run-stages.png)).
- [ ] Select **Report 2026-10-05 →** and **Alerts →** to open what the run produced.
- [ ] Run it again. Expect **Same files again** for each delivery and no new records or alerts.

## 3. Watch a delivery being held

Copy one practice delivery into a new folder inside `intake/incoming/`. In the FixDesk file, rename the `Priority` column to `Urgency`. Run the pipeline.

- [ ] Expect **Delivery held** and **Held, nothing loaded**, with the reason "required column missing: Priority" and what to fix ([screenshot](held-delivery.png)).
- [ ] Only the `WHY-HELD.md` note goes to `intake/quarantine/` for this unrecognized layout. Remove the restricted source from `incoming/` before retrying. The reports and alerts are unchanged.
- [ ] Other reasons you can try: an unknown code such as "Arrived"; an amount in euros; a blank occupancy count; a file cut short (the "Rows:" count disagrees); two different versions of the same work-order step; a later export that changes an earlier week; a delivery sent before the week before it; an empty or oversized file.
- [ ] Record review or correction minutes for a delivery in the **Deliveries** table. They are kept per delivery and step, never per person, and are shown separately from processing time.

## 4. Who can see runs

- [ ] `org1.admin` sees the **Runs** tab with this organization's runs and held deliveries.
- [ ] `org1.rentals` has no Runs tab. Opening `http://127.0.0.1:8765/api/runs` answers 403.
- [ ] `org2.admin` sees an empty Runs tab: their firm has no approved client mapping, so **Run the pipeline** is unavailable.
- [ ] `operator` sees **Issues → Run health by organization**: stage results and timings only, with no delivery names, reasons or figures ([screenshot](operator-run-health.png)).

## 5. Release new code safely

```sh
python3 -m throughline release
```

- [ ] This runs the full test suite, the documentation checks and three backtests. The backtests run reporting and monitoring on a disposable copy of the live workspace, then the whole intake pipeline on a fresh fictional firm. It takes several minutes.
- [ ] If everything passes, the code is copied to `build/release/` and the keep-alive restarts the server it started, now from the new release. The Issues panel shows the restart.
- [ ] If anything fails, the release is blocked, the running workspace is left alone and a report is written to `build/throughline/issues/releases/` on this Mac. There is no option to skip a check.

## 6. Run everything

```sh
python3 -m unittest discover -s tests
python3 -m throughline autotest
```

- [ ] Expect 117 tests ending in `OK` (about 5 minutes) and an auto-test of **33 passed, 0 failed, 0 skipped** (35 since [Phase 3.5](../phase-3.5/README.md) added the registry and gateway checks). The new checks are **Intake and runs: messy exports, held delivery, repeat, one run at a time** and **Release: failed checks block the release; the old workspace keeps running**.

## What was measured

Measured December 21, 2026 on one ARM64 Mac (macOS 26.2, Python 3.12.7), on a fresh fictional firm. Your numbers will differ.

| Stage | Processing time |
|---|---|
| Find deliveries | under 0.01 s |
| Map and validate three deliveries | 0.30 s |
| Three backtests | 4.5 s |
| Build and verify reports | 1.6 s |
| Monitor KPIs, including its own three backtests | 2.1 s |
| Whole run | 8.5 s |

**Human review and correction time** is recorded per delivery in the Runs tab and reported apart from processing time. No human review has been timed yet, so there is no figure to report. Time Richard's and Lloyd's review of this checklist to start one.

## Tested and not tested

**Tested:**
- Three layouts map exactly.
- A wrong mapping is caught by the approved controls.
- Held deliveries: missing columns, unknown codes, units, blanks, empty, huge, truncated and stale files, mismatched dates.
- Duplicates (exact ones counted, conflicting ones held).
- A conflicting resubmission, an export that changes an earlier week, and an out-of-order delivery.
- Repeated deliveries, a reporting failure followed by a successful retry, a run killed mid-way and then completed, two simultaneous runs, and access by role.
- A failed release check that leaves the old server running.

**Not tested or not approved:**
- Real client exports or a second client's mapping in live use.
- Uploads from another computer, hosting or notifications.
- Scheduled intake.
- Recovery of a release folder deleted by hand. Fix: run `release` again.

**Intake limits (founder-approved).** The founder approved these four limits on December 21, 2026 ([decision](../../business/decision-log.md#2026-12-21--phase-3-intake-limits)):
- A maximum of 50 MB and 1,000,000 rows per export.
- A delivery counts as stale when its latest work-order activity is more than 7 days before the cutoff.
- Deliveries must arrive in date order.
- A resubmission that differs from an accepted one is held for ThroughLine review rather than replacing anything.
