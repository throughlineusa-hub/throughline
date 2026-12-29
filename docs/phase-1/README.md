# ThroughLine | Phase 1 testing checklist (Operational Stage 2: Verified Modeling & Immutable History)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Although built first chronologically, these capabilities belong to **Stage 2 — Verified Modeling & Immutable History**, executing *after* Stage 0 Governance/Scope and **Stage 1 Data Intake, Screening & Organization** ([Phase 3 checklist](../phase-3/README.md)). Why this stage sits here: deterministic reporting turns already-screened, organized records into reproducible metrics and immutable dated cutoffs—creating the verified ground truth that Stage 3 detection and the Stage 6 always-on Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational) grade future forecasts against.

**Fictional practice exercise for Richard and Lloyd.** Can the firm's admin verify a report, spot a failed step and recover without duplicating records? Each person can run this [Phase 1 exercise](../../business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) on their own Mac.

## 1. Open the workspace

If the server is running, open [ThroughLine on this Mac](http://127.0.0.1:8765/). Otherwise open Terminal in the project folder containing `throughline` and `tests`. On the original Mac, use `cd "$HOME/Documents/Default Project"`. For a new copy, [extract the entire ZIP and check Python](../running-on-different-machines.md#choose-the-task) first.

```sh
python3 -m throughline demo
python3 -m throughline prepare
python3 -m throughline serve
```

Leave that window open. Sign in as `org1.admin`. Use your existing password or follow the [first sign-in instructions](../local-workspace.md#sign-in-and-accounts) on this computer.

## 2. Check the workflow and the figures

- [ ] Choose **Automation Center → Run now**. Watch the six steps from **Backtest 3 times** through **Refresh timeline**. Under the [automation backtest rule](../../automation-rule.md), the run replays itself three times in disposable copies before it touches the real files, so it takes about 8 seconds.
- [ ] Open **Run history → Details**. Expect **Successful**, three passing backtests, three verified reports and a last verified cutoff of **October 5, 2026**. An empty archive adds three deliveries. If all three are already loaded, zero new deliveries is correct.
- [ ] Run it again. Expect a new attempt with **0 new deliveries**. The archive still contains 5,796 distinct events. In a second Terminal window, `python3 -m throughline automate --status` shows the same attempts in UTC.
- [ ] Choose **Review maintenance → R01**. For the week starting September 28, check **18 new = 11 closed + 6 open + 1 canceled**. All 11 closures have known waits. The [median from assignment to first visit](../../synthetic/expected-results.md#fictional-automation-checks) is **37.93 hours**.

## 3. Check access and recovery

- [ ] Sign out between [practice accounts](../local-workspace.md#sign-in-and-accounts). `org1.rentals` sees R01 and R02; `org1.association` sees A01. `org2.admin` sees only its own organization. None can open the first firm's Automation Center.
- [ ] In a second Terminal window in the project folder, run the command below. It uses disposable folders to test missing or changed files, incorrect calculations, overlapping and interrupted runs, access and recovery. Expect ten tests ending in `OK`; they take about two minutes.

```sh
python3 -m unittest discover -s tests -p 'test_automation.py' -v
```

- [ ] To reproduce the failure yourself, follow the [isolated retry exercise](../property-backend.md#practice-a-failure-and-retry). Compare the result with the screenshots below.
- [ ] Sign in as `operator` and select **Issues → Run auto-tests now**, or run `python3 -m throughline autotest` from Terminal. With all three reports verified, expect **31 passed, 0 failed, 0 skipped** (25 when Phase 1 was saved; Phases 2 and 2.5 added six checks). For a failure, open the check's details and use its reproduction command.

## Saved demonstration

**Fictional run on one Mac, December 20, 2026, before the backtest rule.** These screenshots came from a separate test workspace. Runs now also show **Backtest 3 times** and take about 6 seconds longer. Your run numbers and times may differ.

| Attempt | Result | Duration | New deliveries |
|---|---|---:|---:|
| 1 | Verified all three dated reports | 2.29 s | 3 |
| 2 | [Stopped at Update history](failed.png) after the September 21 export layout changed | 0.34 s | 0 |
| 3 | [Successful retry](recovered.png) after restoring the original layouts | 1.83 s | 0 |

All 19 report files matched the first run byte for byte after both the failure and the retry. The earlier report stayed available throughout. A successful run prepares the evidence for analyst review.
