# ThroughLine | Phase 2 testing checklist (Operational Stage 3: Signal Detection, Risk Scoring & Predictive Discovery)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Build Phase 2 lives at **Stage 3 — Signal Detection, Risk Scoring & Predictive Discovery**, running strictly *after* Stage 1 Data Intake/Organization and Stage 2 Verified Modeling. Why this stage sits here: detection rules, prior-window `σ`/ERM risk scoring (`TL-GOV-006`), and deterministic predictive blind-spot scanners (`TL-ANL-008`, fictional Tier 1 prototype operational) must evaluate only verified Stage 2 history so noisy or incomplete imports never trigger false alarms—and every signal emitted here feeds the Stage 6 always-on Calibration Ledger so ThroughLine learns which rules and early warnings truly help each client.

**Fictional practice exercise for Richard and Lloyd.** Can the firm see which measures need attention, which are held for missing or withheld data and which need no action, and can it review an alert without losing the evidence? Each person can run this [Phase 2 exercise](../../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) on their own Mac after the [Phase 1 checklist](../phase-1/README.md).

**Terms used here.** A **rule** is a fixed test on a measure, written in the [fictional rule file](../../synthetic/monitoring-rules.json). A **baseline** is the earlier range the latest period is compared with. An **alert** is a check that needs a person. A **backtest** is a full rehearsal of the run in a disposable copy. The [glossary](../../learning/glossary.md) explains each term with a ThroughLine example, and the [Alert Center guide](../local-workspace.md#alert-center) describes every screen.

## 1. Open the workspace

If the server is running, open [ThroughLine on this Mac](http://127.0.0.1:8765/). Otherwise open Terminal in the project folder and start it as in Phase 1:

```sh
python3 -m throughline demo
python3 -m throughline prepare
python3 -m throughline serve
```

Sign in as `org1.admin`. If the three cutoffs are not loaded yet, choose **Automation Center → Run now**; monitoring starts by itself after a successful reporting run.

## 2. Check detection

- [ ] Open **Alerts → Monitoring runs → Run monitoring now**. Watch **Backtest 3 times** pass three times, then **Check verified reports → Evaluate rules → Update alerts → Verify alert history**. It takes about 2 seconds. Open **Details**: three passing backtests, 3 verified cutoffs and 99 checks.
- [ ] Open **Alerts**. Expect six active alerts: two operational problems, two missing information and two withheld results, and **31 checks with no action needed** at the October 5 cutoff (28 when Phase 2 was saved; the [December 21 rule changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) added an open-work check for three properties).
- [ ] Open **Sustained increase in first-visit wait** for R01. Check the current value **37.93 h** (week of September 28), the earlier range **16.52 h to 20.03 h**, and **32 of 75** routine repairs still open in the recent four weeks against **22 of 67** before. Read the hypotheses: they are possibilities to test, not findings.
- [ ] Open R02's two missing-information alerts. The first-visit comparison is held because only **7 of 8** weekly medians are reportable. July rent collection is **unknown**, drawn hatched, never as zero.
- [ ] Open A01's withheld result: only **4 of 8** weekly medians are reportable, so no comparison is made.
- [ ] Open **Make-ready time rose 3 months in a row** for R01. It was detected at the September 21 and 28 cutoffs and is marked **not detected at the latest cutoff**. That is an observation, not proof the problem went away.
- [ ] Run monitoring again. Expect **0 new alerts** and **0 evidence records added**: repeating a run never duplicates alerts.

## 3. Review an alert and check access

- [ ] On the R01 alert, add a note and choose **Acknowledge**, then **Start review**. Try **Resolve** without a resolution or note: it is refused. Resolve it with a reason and a note. The alert's audit trail lists each change with your name and time, and the resolution box says that resolving does not show the outcome improved.
- [ ] Stop the server with Ctrl+C and start it again. Sign in: the alert keeps its status.
- [ ] Sign in as `org1.rentals`: only R01 and R02 alerts, with no management buttons. As `org1.association`: only A01. As `org2.admin`: no alerts. As `operator`: no Alerts tab; **Issues → KPI monitoring runs** shows run results and timings only.
- [ ] As `org1.admin`, open **Alerts → Rules**. Try a margin outside the limits shown: it is refused. Change one priority, save and find the entry in the **Rule change log**.

## 4. Check failure and recovery

Run these in a second Terminal window. They use disposable folders, never your workspace.

```sh
python3 -m unittest discover -s tests -p 'test_monitoring.py' -v
python3 -m throughline monitor --status
```

- [ ] Expect 20 tests ending in `OK` in about 90 seconds. They cover correct detection, false-positive prevention, missing, stale and conflicting data, insufficient history and small groups, duplicate prevention, resolution and recurrence, organization and employee limits, interrupted processing and recovery, preservation of earlier evidence, no-alert situations and a failed backtest that blocks the live run.
- [ ] `monitor --status` lists recent runs in UTC and every alert with its priority and status, without starting a run.
- [ ] Sign in as `operator` and choose **Issues → Run auto-tests now**, or run `python3 -m throughline autotest`. Expect **31 passed, 0 failed, 0 skipped** (27 when Phase 2 was saved; Phase 2.5 added four checks), including **Monitoring: worked answers, access, restart and a broken report** and **Server: alert access**.

## Saved demonstration

**Fictional run on one Mac, December 21, 2026.** Your run numbers and times may differ.

| Screen | What it shows |
|---|---|
| [Alert Center](alert-center.png) | Six active alerts at the October 5 cutoff, with filters and summary cards. |
| [R01 evidence](alert-evidence.png) | The worked answer: 37.93 h against an earlier range of 16.52 h to 20.03 h, 32 of 75 open against 22 of 67. |
| [Failed backtest](failed.png) | A verified report was changed after it was built; backtest 1 stopped the run and no alert changed. |
| [Recovered](recovered.png) | After restoring the report, the retry passed all three backtests and added nothing. |

Monitoring prepares evidence for analyst review. It does not approve a finding, establish a cause or decide what to change.
