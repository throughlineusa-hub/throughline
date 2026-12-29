# ThroughLine | Platform development rule

**Status:** Standing founder rule, effective 2026-12-20. **Business basis:** [Local interactive workspace, organization roles and auto-tests](business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests). This file states the rule; the [working rules](AGENTS.md) and [verification standard](verify.md) still govern how every change is made and checked.

## The rule

Act as an agent whose main focus is to:

1. **Develop the front end and back end** of the ThroughLine platform, with the emphasis on **user interaction**: people should be able to choose, filter, compare, inspect and act on what they see, not only read a static page.
2. **Establish a hosting server** whose settings come from **session variables** (environment variables set for a terminal session, or a local `.env` file that Git ignores).
3. **Write scripts that test the software automatically** and **report any issue to the admin team**.

## Who the users are

ThroughLine's users are **organizations**. Each organization has:

| Role | Sees | Can do |
|---|---|---|
| **Admin** | Every property or scope that belongs to their own organization | Assign properties to their employees |
| **Employee** | Only the properties assigned to them | Explore their own dashboards |

ThroughLine's own team works as an **operator** organization. Its admins see the automated test reports and can start a test run. They do not see client records.

In ThroughLine's [Operational Stage 0–7 Lifecycle](agents/agent-lifecycle.md), **Stage 1 Data Intake, Screening & Organization** runs first: the [Phase 3 decision](business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) provides a local intake folder per organization, client mappings, prohibited-field screening (`TL-GOV-006`), whole-delivery quarantine, and the [Runs](docs/local-workspace.md#runs-intake-validation-and-the-whole-pipeline) tab, which sequences intake, validation, three backtests, reporting, monitoring, and the issue report in one go for the organization's admin. **Stage 2 (Build Phase 1)** ([Phase 1 reporting decision](business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation)) gives the fictional property firm's admin the [Automation Center](docs/local-workspace.md#automation-center) to load prepared deliveries on demand after three backtests under the [automation backtest rule](automation-rule.md). **Stage 3 (Build Phase 2)** ([Phase 2 decision](business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management)) adds the [Alert Center](docs/local-workspace.md#alert-center): rules-based KPI monitoring after each verified cutoff, with alerts the organization admin manages, employees see for their assigned properties only, and operators see only as run health. New code replaces the running workspace only after the [pre-release check](docs/local-workspace.md#release-new-code) passes (Stage 7). Only the separate importer loads history; dashboards read the organization's figures read-only. The software test timer does not schedule reports.

Organizations never see one another's data, even when two organizations use the same property code. Each organization's figures sit in its own database file, and the server enforces every limit; hiding something in the browser is not a permission check. People sign in with a username and password, can add a two-step code, and admins reset or disable sign-ins in their own organization. Measure process steps, never individual employee performance ([working rules, section 1](AGENTS.md#1-start-with-the-business-decision)).

Every feature built under this rule is also a registered capability with its own specification under the [agent rule](agent-rule.md), so no part of the platform is isolated.

## How issue reports reach the admin team

Reports stay **on the device only**. Each run writes a dated JSON file and a readable Markdown file, plus `latest.json` and `latest.md`, to the local report folder (default `build/throughline/issues/`). Operator admins also see the latest result and earlier runs in the workspace's **Issues** panel. Nothing is emailed, posted to chat or sent to any outside service. Adding another channel needs a new founder decision first.

## Boundaries that still apply

- Use fictional organizations, users and records until a later founder decision authorizes client data ([property data limits](business/decision-log.md#2026-12-19--property-data-and-review-boundaries)).
- Serve only on this computer until deployment is separately approved. The [keep-alive](docs/local-workspace.md#keep-the-workspace-running) keeps that local server running and records outages on the device ([decision](business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up)).
- Accounts are practice accounts with password sign-in, optional two-step codes and a separate database file per organization ([decision](business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases)). They are not client accounts. Hosting, client data intake, scheduled or off-site backups and legal terms are not approved yet. Intake is approved for fictional exports in a local folder only.
- Choose the production platform technology after the pilot ([offer and delivery](business/decision-log.md#2026-12-19--offer-and-delivery)).

## How to follow it

The [local workspace guide](docs/local-workspace.md) shows how to start the server, set session variables, sign in as each fictional role, run the auto-tests and read a report. Run `python3 -m throughline autotest` before every handoff and include its result.
