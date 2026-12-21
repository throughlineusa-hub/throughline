# ThroughLine | Phase 2.5 system integrity assessment

**Version:** 1.2 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype assessment, not a production certification · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

**Question for the founders:** Can a buyer trust a ThroughLine finding enough to act on it, and where would that trust still break? This page records what we checked, what we found, what we fixed and what remains. It covers the fictional workspace only. The [testing checklist](README.md) shows how to repeat each check.

**How to read the labels.** A **confirmed defect** was reproduced or shown by a failing check. A **potential risk** is a weakness we can describe but did not see cause a wrong result. **Severity** is the harm to a buyer's decision if it happened; **likelihood** is how often it would happen in the fictional exercise. A **rule limitation** means the code does exactly what the written rule says, but the rule misses something a careful reviewer would want.

## 1. Verified baseline before changes

The Phase 2 commit (`f79973d`) was the baseline. On December 21, 2026 it passed 77 tests, the auto-test (27 passed, 0 failed), the documentation and PDF checks, and the worked answers: R01 37.93 hours with 32 of 75 still open against 22 of 67; R02 and A01 comparisons held. Phase 2.5 work started by the OpenCode assistant was reviewed, backed up and kept after it passed 87 tests; this assessment covers both.

## 2. Findings

### Confirmed defects (fixed in this milestone)

| ID | Finding | Severity | Likelihood | Business impact | How it was confirmed | Remedy and check |
|---|---|---|---|---|---|---|
| D1 | Threshold comparisons used binary floating point. A total fall of exactly 0.6 points was read as 0.5999 and missed. | High | Low (only at exact edges) | A real deterioration at the setting's edge raises no alert. | Reproduced on the Phase 2 code: `no_action` for 94.6, 94.4, 94.2, 94.0 with a 0.6 margin. | Decimal differences in [`monitoring.py`](../../throughline/monitoring.py). Scenario "Fall exactly equal to the margin". |
| D2 | A measure with every month unknown produced no check at all. | High | Low | A property missing all rent totals looked like it had nothing to report, not a gap. | Reproduced on the Phase 2 code: the monthly provider returned nothing. | The measure now yields a missing-information check. |
| D3 | Returning a rule setting to an earlier value showed the newest recorded evaluation, not the one in force. | Medium | Medium | The dashboard could show findings from settings no longer used. | Code review; covered by `test_saved_settings_survive_change_and_reversion`. | A selected evaluation per cutoff. |
| D4 | No-action checks kept only a title, so they could not be reproduced later. | Medium | High | "Nothing needed" could not be verified after the fact. | Code review. | Quiet checks store sealed evidence; all 99 checks replay in the tests. |
| D5 | The monthly trend could rely on months outside the checked window when the trend was longer than the baseline. | Medium | Low (not with default settings) | A trend could rest on an unreported month. | Code review. | The window now covers both tests in full. |
| D6 | Saving a rule setting read the settings before taking the write lock. | Medium | Low | Two admins saving at once could lose one change. | Code review. | Read and write inside one locked transaction. |
| D7 | A password reset or disable made from Terminal did not end sessions already open in the running server. | Medium | Low | A removed person could keep reading until the session expired. | `test_permissions_rechecked_and_reset_outside_server_expires_session`. | Sessions carry a security revision checked on every request. |
| D8 | An auto-test failure message could print a response body that contained a temporary password into the issue report. | Medium | Low (only on failure) | A practice password could be stored in a device-only report file. | Code review of `autotest.py`. | Messages name the check and status only; a test confirms no password appears in a report. |
| D9 | Two-step confirmation and its attempt counter were separate writes. | Low | Low | A racing request could get an extra guess. | Code review. | One transaction; attempts counted with the challenge. |
| D10 | Report verification compared `metrics.json` only. An edited CSV or HTML report went unnoticed. | Medium | Low | A changed spreadsheet could be shared as verified. | `test_edited_report_invalidates_warm_cache_and_blocks_monitoring`. | Every dated artifact is rebuilt and compared. |
| D11 | The screened snapshot joined the weekly view twice, ranking every event again. | Low (speed) | Always | Slower reports as data grows. | [Benchmark](README.md#performance): 59 → 40 ms at 5,796 events; 638 → 430 ms at 57,960. | Reuse the screened cohort keys. |

### Potential risks and rule limitations (not changed)

These are listed with owners and next steps in the [risk register](risk-register.md). The four rule limitations come from the independent scenarios in section 4 and need a founder decision before any rule changes.

## 3. Traceability: "Verify this finding"

Every weekly figure, monthly measure, eight-week comparison and saved alert check has a **Verify this finding** button. The server checks the person's assigned properties, rebuilds the result from the verified dated report and shows:

- **Source and version:** the delivery layout and files, the reporting cutoff (exclusive) and the calculation version.
- **Rule version:** rule ID, rule-file version, settings, engine version and the evidence fingerprint.
- **Eligible and excluded records:** counts such as "9 of 11 closed timed", with the rank used for each median.
- **Known, missing and withheld observations:** each period shows its status; gaps are never zero.
- **Numerator, denominator and units:** for example "180,000 ÷ 200,000 cents due × 100".
- **Baseline, limitations and verification time:** when the server checked the report.

It never shows request IDs, event rows, free text or any record outside the person's scope. If a saved report no longer matches its history, verification returns **Finding held** and monitoring refuses to run ([screenshot](verify-held.png)). Changing a rule setting adds a new evaluation and keeps the earlier one, which still replays under its own rule version.

## 4. Independent validation

[`validation.py`](../../throughline/validation.py) checks the engines against answers written by hand. It does not reuse the engines' outputs.

| Check | Cases | Result |
|---|---:|---|
| Hand-calculated KPI values from an eight-request example, including zero denominators | 40 values | 40 matched |
| Rule mechanics: every monthly rule in both directions, missing, withheld and edges | 54 | 12 detected, 22 correctly quiet, 11 missing, 9 withheld; 0 false alarms, 0 misses |
| Named business scenarios (14 categories) | 31 | Rule matched the hand answer in 31 of 31. Against a careful reviewer: 14 detected, 0 missed, 0 false alarms, 12 correctly quiet, 5 held |

The first run, with 23 scenarios, found four **rule limitations**: the rule did what it says, but missed what a careful reviewer would want. On December 21, 2026 the founder [approved all four changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes). They are now built, with new hand answers and the engine raised to version `2026-12-21.4`, so earlier evidence stays under its own version:

| Scenario | Before | Change built | Now |
|---|---|---|---|
| Occupancy slides too slowly to notice | Missed: five falling months totaled 2.0 points; the rule saw only three moves (1.2). | Longer trend: a fall in every one of the last five months, at least the margin in total. | Detected |
| Every August dips | False alarm on a seasonal low. | Same month last year: recorded as seasonal when last year also broke its range and this year is no worse by more than the margin. Needs 16 months. | Quiet, recorded |
| One extreme month hides a doubling | Missed: a 140-day month in the baseline hid a jump from 13 to 30 days. | Robust baseline: a month more than three margins beyond the baseline median on the adverse side is set aside. | Detected |
| Faster closures while open work grows | Missed: nothing watched open work. | Open-work rule: routine requests still open at each intake week's own cutoff. | Detected |

New contrasting cases check each change does not overreach: a dip with only one year of history and an August worse than last year are still flagged; a high month within three margins stays in the baseline; open work level with the earlier weeks stays quiet.

**The last limitation is resolved:** a slide interrupted by one better month (96.4% to 94.8% over five months with one rise) was not flagged, because the longer trend required a fall in every month. The founder [allowed one better month](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide); it is now detected. Two new quiet cases check that ups and downs are not flagged: two better months, and one better month that swings back by more than the margin. Engine `2026-12-21.5`, rules `2026-12-21-v3`. The range test also fires when a value is **more than** the margin beyond the baseline while the trend tests fire at **at least** the margin; both behave as written and the rule file says so.

## 5. Security, privacy and access

Checked with fictional organizations and throw-away accounts in automated tests and the auto-test. Results are from December 21, 2026 on one Mac.

| Control | Evidence |
|---|---|
| Organization isolation, including the same scope code in another organization | Auto-test "Server: organizations are isolated"; another firm gets 404 or nothing. |
| Employee property limits, including Verify this finding and alerts | Auto-test "Server: alert access" and "Server: Verify this finding and privacy"; tests in `test_trust.py`. |
| Admin-only management, rule settings and free-text notes | `test_malformed_settings_are_refused_and_free_text_is_admin_only`: employees never see notes or who wrote them. |
| Operators see run health, not business records | Auto-test "Server: operator tools"; operators get 403 on alerts and verification. |
| Session expiry, sign-out and revocation | 60-minute sessions; sign-out ends the session; a reset, disable, password change or two-step change ends every session (D7). |
| Passwords | Salted scrypt hashes, lockout after 5 failures, weak passwords refused, temporary passwords must be changed, optional two-step codes used once. |
| Restricted database access | Dashboards open each organization's database read-only and cannot attach another file; data files that are links are refused. |
| Errors and logs | Error bodies omit folder paths and internals; request logs record routes and times only; issue reports omit response bodies (D8). |
| Small-group suppression | Groups under five are withheld, and values that would reveal them by subtraction (missing visits, survey counts, renewals, cycle counts) are withheld too. |
| Requests from other sites and hosts | A custom header, `SameSite=Strict` cookies and host checks refuse cross-site and foreign-host requests. |

**Still needs independent professional review before any real data:** encryption at rest (the Mac's disk encryption was not checked), transport encryption beyond this computer, password-reset and recovery procedures, secure deletion, dependency and operating-system patching, logging retention, a penetration test, and a privacy review of small-cell disclosure rules with a real client. **The prototype is not production-certified.**

## 6. Reliability and recovery

| Failure | How it was tested | Result |
|---|---|---|
| Server crash or a port that stops answering | Keep-alive tests and auto-test | Restarted after a crash or 3 failed checks; another program is never stopped. |
| Interrupted reporting or monitoring | Simulated power cut part-way through a live run | Nothing saved; retry succeeds with no duplicates. |
| Failed report generation | Damaged draft and failed timeline replacement | Previous verified timeline stays available. |
| Failed monitoring after successful reporting | New test: the engine faults after reports publish | Reports stay published, alerts unchanged, the admin's message has no internals, the retry adds nothing. |
| Corrupted or unavailable inputs | Changed and missing deliveries; changed verified reports | Backtest 1 stops the run; real files unchanged. |
| Concurrent runs | Second process and second request while a run holds the lock | Refused as busy. |
| Restore of the last verified state | [Recovery exercise](recovery-exercise.md) in a disposable copy | A damaged restore is refused; the verified restore keeps calculations, records, assignments, alert status, evidence and audit history. |

**Measured on one Mac:** copy 0.07 s (4.0 MB), verified restore 1.2 s, gated retry with all backtests 9.4 s. **Possible data loss:** anything written after the last verified copy. An [on-demand verified backup](pre-production-checklist.md#on-demand-backup-approved) was approved and built on December 21, 2026 (backup 1.1 s, verify 1.0 s, restore 1.1 s on fictional data); nothing runs on a schedule.

## 7. Readiness

| Category | Status | Evidence | What is missing |
|---|---|---|---|
| Development | **Ready** | Tests, auto-test, independent validation, recovery drill and documentation checks pass on one Mac. | A second Mac, Windows and Linux are not verified. |
| Fictional demonstration | **Ready** | Workspace runs under the keep-alive; walkthroughs, screenshots and the [buyer demonstration](buyer-demo.md) use fictional records only. | Human review of the walkthrough by Richard and Lloyd. |
| Pilot | **Not ready** | — | Founder decisions on client data, rule settings with the client, a backup schedule and drive, hosting or portal delivery, signed data agreement and professional security review. See the [pre-production checklist](pre-production-checklist.md). |
| Production | **Not ready** | — | Everything for the pilot, plus a chosen platform stack, monitoring, support, incident response and certification. |
