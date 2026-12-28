# ThroughLine | Automation backtest rule

**Status:** Standing founder rule, effective 2026-12-20. **Business basis:** [Three backtests before automation and a workspace that stays up](business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up). The [platform development rule](platform-rule.md), [working rules](AGENTS.md) and [verification standard](verify.md) still govern how every change is made and checked.

## The rule

**Every automation must pass three backtests in a row before it executes.** An automation is any job that changes data, history or reports without a person doing each step. Today there are two: the [Phase 1 reporting workflow](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) in the Automation Center and `python3 -m throughline automate`, and [Phase 2 KPI monitoring](business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management) in the Alert Center and `python3 -m throughline monitor`.

Each automation is a registered capability under the [agent rule](agent-rule.md); its specification names its three backtests, and the registry check confirms every automation has tests.

A **backtest** replays the automation on the same inputs in a disposable copy and checks the result against known answers, without touching the real files. The three backtests are:

| Backtest | Starts from | Must show |
|---|---|---|
| 1 · From an empty archive | Copies of the prepared deliveries only | Every delivery loads and the worked answers match |
| 2 · From today's saved history | A copy of the current history and reports | Earlier verified reports stay byte for byte the same |
| 3 · Repeat on the same copy | The result of backtest 2 | Nothing is added twice and no report changes |

All three must produce identical reports. Then the live run executes and may publish only reports identical to the backtested ones.

KPI monitoring applies the same three backtests to its alert history: 1 starts from an empty alert history and must find the worked answers; 2 starts from a copy of today's alerts and must leave every recorded piece of evidence and every status a person set unchanged; 3 repeats on that copy and must add nothing. All three must produce the same findings, and the live run must match them before it commits.

## When a backtest fails

- The live workflow **does not run**. The real history and reports stay exactly as they were.
- The attempt is recorded as failed or incomplete, with which backtest stopped, at which step and what to fix. The firm's admin sees it in **Automation Center → Run history** or **Alerts → Monitoring runs**; operators see monitoring run health in **Issues**; the command line prints it and exits with an error.
- Fix the cause and start again. Never weaken, skip or edit a check to force a pass. There is no switch to turn backtesting off.
- The same applies if the real files change while the backtests run.

## Adding a new automation

A new automation cannot be turned on until it has its own three backtests with known answers, a deliberately broken case that the backtests stop, and a live check in `python3 -m throughline autotest`. For future predictive or continuous-learning capabilities ([`TL-ANL-008`](agents/analytics/continuous-learning-agent.md), Operational Stages 3 & 6), add walk-forward historical accuracy backtests on prior verified periods as well, and negotiate any unattended workflow automations in writing with the client while keeping bottom-line decisions and rule/model promotions strictly human-approved ([December 28 decision](business/decision-log.md#2026-12-28--operational-stage-0-7-lifecycle-continuous-learning-engine-and-tiered-workflow-autonomy)). Record the founder decision first.

## Keeping the workspace up

The keep-alive in the [workspace guide](docs/local-workspace.md#keep-the-workspace-running) restarts the server only after three failed health checks in a row or a crash. It never changes data, so it needs no backtest. It records every outage and restart on this device only.

## How to check it

Run `python3 -m throughline autotest`. Its **Automation: three backtests before every run** check runs the workflow in a disposable folder, then deliberately breaks a delivery and confirms the live run is blocked with the real files untouched. Its **Monitoring: worked answers, access, restart and a broken report** check does the same for KPI monitoring by changing a verified report.
