# ThroughLine | Phase 2.5 testing checklist (Operational Stages 4 & 7: Verification, Integrity & Recovery)

**Operational role ([Stages 0–7](../../agents/agent-lifecycle.md#operational-lifecycle-stages-07-how-throughline-runs-and-learns-from-itself)):** Build Phase 2.5 spans **Stage 4 — Verification, MCP Packaging & Governed AI Synthesis** (`Verify this finding` independent replay) and **Stage 7 — Platform Ops, Release & Closeout** (verified backups, disaster recovery, release procedure, and independent validation benchmarks). Why these controls sit here: ThroughLine cannot safely synthesize findings or learn from its own Calibration Ledger (`TL-ANL-008`, fictional Tier 1 prototype operational) unless every figure can be independently reproduced and every historical snapshot survives damage or upgrade unchanged.

**Fictional practice exercise for Richard and Lloyd.** Can a buyer check a ThroughLine finding for themselves, see what is missing and trust that nothing was quietly changed? This checklist tests the [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) after the [Phase 2 checklist](../phase-2/README.md).

| Document | Use it to |
|---|---|
| [System integrity assessment](integrity-assessment.md) | See what was audited, the defects fixed, security and recovery evidence and readiness |
| [Calculation verification walkthrough](calculation-walkthrough.md) | Check KPI figures by hand, then with the software |
| [Recovery exercise](recovery-exercise.md) | Damage and restore a disposable fictional firm |
| [Buyer demonstration](buyer-demo.md) | Show a business owner how to check a finding |
| [Remaining-risk register](risk-register.md) | See what is still open and who decides |
| [Pre-production checklist](pre-production-checklist.md) | See what must be true before real data, and how to use the on-demand backup |
| [Release procedure](release-procedure.md) | Make and undo a change without invalidating earlier evidence |

**New terms.** **Traceability** means every number can be followed back to its source, period, calculation and rule version. An **independent check** compares a result with an answer worked out another way. A **rule limitation** is a case where the code follows the written rule but the rule misses something. The [glossary](../../learning/glossary.md) has these and the other Phase 2.5 terms.

## 1. Open the workspace

Open [ThroughLine on this Mac](http://127.0.0.1:8765/), or start it as in the [workspace guide](../local-workspace.md#start-the-workspace). Sign in as `org1.admin`. If no alerts show, choose **Automation Center → Run now**.

## 2. Verify a finding yourself

- [ ] **Alerts → Sustained increase in first-visit wait → Open.** Read **In plain language**: the eight questions from "What happened?" to "What should be measured afterward?" Each answer is labeled as a verified observation, missing information, a withheld result, a recommendation or no action needed.
- [ ] Select **Verify this finding**. Expect **Report and rule replay matched**, eight weeks with counts and ranks, the rule version and the evidence ID ([screenshot](verify-finding.png)).
- [ ] On **Maintenance**, verify the week of September 28 for R01: 11 of 11 timed, **37.93 h**. Work it again with the [walkthrough](calculation-walkthrough.md#5-check-a-real-workspace-figure).
- [ ] On **Property measures**, verify R02 for July 2026: collection is **Unknown**, not 0%.
- [ ] Sign in as `org1.association` and try to verify R01 by changing the address bar: refused. Sign in as `operator`: no verification at all.

## 3. Check the independent answers

```sh
python3 -m throughline.validation
```

- [ ] Expect `40 matched`, 54 rule-mechanics cases with no false alarms or misses, and 31 named business scenarios where the rule agrees with the hand answer in all 31.
- [ ] Expect no **RULE LIMITATION** line. Four earlier limitations were fixed by the [founder's rule changes](../../business/decision-log.md#2026-12-21--four-fictional-monitoring-rule-changes) and the last by [allowing one better month](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide); find "A slide interrupted by one better month" (now detected) and "A swing back is not a small bump" (quiet). See the [integrity assessment](integrity-assessment.md#4-independent-validation).

## 4. Break it and recover

- [ ] Run the [recovery exercise](recovery-exercise.md): `python3 -m throughline.recovery`. Expect the damaged restore refused and everything preserved, in about 20 seconds.
- [ ] Run the backup exercise: `python3 -m throughline.backup`. Expect a verified copy without the login file, a damaged backup refused and a restore that matches, in about 15 seconds. For the real workspace, use [the backup commands](pre-production-checklist.md#on-demand-backup-approved) with an encrypted drive.
- [ ] Watch a held finding: in a disposable copy, a changed dated report makes **Verify this finding** say **Finding held** and stops monitoring at backtest 1 ([screenshot](verify-held.png)). The auto-test does this for you.

## 5. Run everything

```sh
python3 -m unittest discover -s tests
python3 -m throughline autotest
```

- [ ] Expect 94 tests ending in `OK` (about 5 minutes) and an auto-test of **31 passed, 0 failed, 0 skipped**, including **Independent KPI and monitoring answers**, **Recovery: reject damage, verify restore and retry**, **Backup: verified copy, damaged backup refused, restore** and **Server: Verify this finding and privacy**.
- [ ] Optional: `python3 -m throughline.benchmark` prints the [performance](#performance) measurements for your Mac.

## Performance

Measured December 21, 2026 on one ARM64 Mac (macOS 26.2, Python 3.12.7) with `python3 -m throughline.benchmark`, in a disposable folder. Your numbers will differ.

| Measure | Result |
|---|---|
| Reporting run with three backtests | 7.0 s |
| Monitoring run with three backtests | 2.1 s |
| Screened snapshot, 5,796 events | 80 ms |
| Screened snapshot, 57,960 events (10× larger isolated copy) | 0.85 s |
| Interval selection after the fix (D11), 1× / 10× | 59 → 40 ms / 638 → 430 ms |
| Dashboard requests after the first (maintenance, review, alerts, verify) | 1 to 2 ms median |
| First alerts request (verifies every report) | 0.37 s |
| Storage: history, alerts, reports | 0.6 MB, 0.45 MB, 0.75 MB |
| Peak memory of the measuring process | 72 MB |

**Human effort is separate.** These are machine times. Record active review and correction minutes separately from waiting time, by process step and never by person, as in the [learning log](../../learning/learning-log.md).

## Saved demonstration

| Screen | What it shows |
|---|---|
| [Plain-language summary](plain-summary.png) | The eight buyer questions answered for the R01 alert |
| [Verify this finding](verify-finding.png) | The R01 alert rebuilt week by week with the rule replay matched |
| [Finding held](verify-held.png) | A deliberately edited dated report: verification refused |

Monitoring and verification prepare evidence for analyst review. They do not approve a finding, establish a cause or decide what to change.
