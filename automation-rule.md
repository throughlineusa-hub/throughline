# ThroughLine | Automation backtest rule

**Status:** Standing founder rule, effective 2026-12-20. **Business basis:** [Three backtests before automation and a workspace that stays up](business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up). The [platform development rule](platform-rule.md), [working rules](AGENTS.md) and [verification standard](verify.md) still govern how every change is made and checked.

## The rule

**Every automation must pass three backtests in a row before it executes.** An automation is any job that changes data, history or reports without a person doing each step. Today that is the [Phase 1 reporting workflow](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation) in the Automation Center and `python3 -m throughline automate`.

A **backtest** replays the automation on the same inputs in a disposable copy and checks the result against known answers, without touching the real files. The three backtests are:

| Backtest | Starts from | Must show |
|---|---|---|
| 1 · From an empty archive | Copies of the prepared deliveries only | Every delivery loads and the worked answers match |
| 2 · From today's saved history | A copy of the current history and reports | Earlier verified reports stay byte for byte the same |
| 3 · Repeat on the same copy | The result of backtest 2 | Nothing is added twice and no report changes |

All three must produce identical reports. Then the live run executes and may publish only reports identical to the backtested ones.

## When a backtest fails

- The live workflow **does not run**. The real history and reports stay exactly as they were.
- The attempt is recorded as failed or incomplete, with which backtest stopped, at which step and what to fix. The firm's admin sees it in **Automation Center → Run history**; the command line prints it and exits with an error.
- Fix the cause and start again. Never weaken, skip or edit a check to force a pass. There is no switch to turn backtesting off.
- The same applies if the real files change while the backtests run.

## Adding a new automation

A new automation cannot be turned on until it has its own three backtests with known answers, a deliberately broken case that the backtests stop, and a live check in `python3 -m throughline autotest`. Record the founder decision first.

## Keeping the workspace up

The keep-alive in the [workspace guide](docs/local-workspace.md#keep-the-workspace-running) restarts the server only after three failed health checks in a row or a crash. It never changes data, so it needs no backtest. It records every outage and restart on this device only.

## How to check it

Run `python3 -m throughline autotest`. Its **Automation: three backtests before every run** check runs the workflow in a disposable folder, then deliberately breaks a delivery and confirms the live run is blocked with the real files untouched.
