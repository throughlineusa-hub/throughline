# ThroughLine | Recovery exercise

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional exercise in disposable copies · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

**Question:** If the workspace files were damaged, could we get back to the last verified state without losing a report, an alert decision, an assignment or a piece of evidence, and how long would it take? The exercise never touches `build/throughline/`, your practice accounts or issue reports.

**New terms.** A **verified copy** is one whose contents we compared with the original before trusting it. **Recovery time** is how long it takes to be working again. **Data loss** is what was written after the copy and is gone. SQLite's **online backup** copies a database safely while it is open, unlike copying the file, which can catch it half-written.

## Run it

```sh
python3 -m throughline.recovery
```

Expect one line saying the damaged restore was refused and everything was preserved, then the measurements. It takes about 20 seconds.

## What the exercise does

1. **Builds a fictional firm** in a temporary folder: the three deliveries, three backtests, verified reports and monitoring.
2. **Adds human work** that must survive: a practice employee assigned to R02, the R01 alert acknowledged, and a rule setting changed.
3. **Takes a verified copy** with SQLite's online backup and checks every database's integrity and full contents, every report and every source file against the original.
4. **Breaks things:** deletes a verified report and the entire alert database.
5. **Tries a damaged restore:** a candidate copy with a corrupted history database. It must be **refused** before anything is accepted.
6. **Restores the verified copy** and proves it: the batch matches a fresh run, all three dated reports rebuild from history (5,796 events), the employee still signs in with the R02 assignment, the R01 alert is still acknowledged with its audit entry, and every report file matches.
7. **Retries the workflow** with all three backtests for reporting and monitoring. It must add no deliveries, alerts or evidence and change no report or decision.

## Results on December 21, 2026

One ARM64 Mac, macOS 26.2, Python 3.12.7.

| Measure | Result |
|---|---|
| Damaged restore | Refused |
| Copy (6 databases, 19 report files, sources) | 0.07 s · 4.0 MB |
| Verified restore | 1.2 s |
| Retry with three backtests for each workflow | 9.4 s |
| Reports, events, assignments, alert status, rule setting, evidence, audit trail | All preserved |
| Data loss | Anything after the copy; nothing in this exercise |

The auto-test runs this exercise as **Recovery: reject damage, verify restore and retry**.

## Other failures and where they are tested

| Failure | Where |
|---|---|
| Server crash or silent port | [keep-alive tests](../../tests/test_keepalive.py) |
| Interrupted reporting or monitoring | [automation tests](../../tests/test_automation.py), [monitoring tests](../../tests/test_monitoring.py) |
| Failed monitoring after successful reporting | `test_failed_monitoring_after_successful_reporting_keeps_both_states` |
| Corrupted or edited reports | `test_edited_report_invalidates_warm_cache_and_blocks_monitoring` |
| Concurrent runs | `test_an_orphaned_run_is_marked_incomplete_and_runs_exclude_each_other` |

## Doing it for real

Use the [on-demand backup](pre-production-checklist.md#on-demand-backup-approved), approved on December 21, 2026: `python3 -m throughline backup create --to FOLDER` makes a checked copy, and `backup restore` puts it into a new empty folder without touching the workspace. The auto-test runs **Backup: verified copy, damaged backup refused, restore** on a disposable firm. Nothing runs on a schedule; never copy `practice-logins.md` anywhere.
