# ThroughLine | Release and change procedure

**Version:** 1.1 · **Revision date:** December 21, 2026 · **Status:** Standing procedure for the fictional workspace · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity); applies with [verify.md](../../verify.md) and the [automation rule](../../automation-rule.md)

**Why:** A change to a calculation, rule or permission can quietly alter what a buyer already relied on. This procedure makes every important change say what it does, prove it and show how to undo it.

## 1. Record the change

Every important change, in the commit message or a linked note:

| Item | Example from Phase 2.5 |
|---|---|
| Business authority | Decision-log entry and date |
| Purpose | "A total fall equal to the margin must count." |
| Affected systems and dependencies | `monitoring.py`; alert evidence; Alert Center |
| Previous and new behavior | 0.6-point fall read as 0.5999 → counted as 0.6 |
| Risk assessment | Changes findings at exact edges; earlier evidence kept under the old engine version |
| Acceptance criteria | Scenario "Fall exactly equal to the margin" detected; worked answers unchanged |
| Test evidence | Test counts, auto-test result, validation output |
| Recovery or rollback | `git revert <commit>`; earlier evidence remains valid under its recorded version |
| Known limitations | What the change does not cover |
| Version and revision date | Engine version, rule-file version, document versions |

## 2. Protect what already exists

- **Calculations:** if a change alters any finding for an evaluated cutoff, raise `monitoring.ENGINE`. Backtest 2 stops any run that would rewrite recorded evidence, so forgetting is caught, not silently accepted.
- **Rules:** settings changes are new evaluations; earlier evaluations, evidence and the rule versions behind them stay readable through **Verify this finding**.
- **Reports:** dated reports are rebuilt and compared before use; a mismatch holds the finding.
- **Permissions:** run the access checks in the auto-test; add a check for any new route, including the same scope in another organization.
- **Data:** never edit `history.sqlite`, `alerts.sqlite` or reports by hand; database triggers refuse edits to evidence and audit trails.

## 3. Verify

Run every command in [verify.md, section 6](../../verify.md#6-required-project-checks), including:

```sh
python3 -m throughline.validation
python3 -m throughline.recovery
python3 -m throughline autotest
```

All must pass. Never weaken or skip a test to obtain a pass; there is no switch to turn backtesting off.

## 4. Release

1. Inspect the full diff and the issue report.
2. Commit locally with the record from step 1. Push only when the founder asks.
3. Run `python3 -m throughline release`. It repeats the full tests, the documentation checks, the capability registry check and three backtests on a disposable copy of the workspace, then installs the code in `build/release/` and the keep-alive restarts the server it started. If any check fails, the old workspace keeps running and a report is written on this Mac ([Phase 3 decision](../../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration)). `python3 -m throughline keepalive status` must then show no out-of-date warning.
4. Run monitoring once and confirm a repeat adds no alerts or evidence.

## 5. Roll back

1. `git revert` the commit (never rewrite shared history).
2. Run `python3 -m throughline release` so the reverted code passes the same checks before it replaces the running workspace, then run the auto-test.
3. Evidence recorded by the reverted code stays under its own engine version; if the reverted code changed findings, raise the engine version again in the revert.
