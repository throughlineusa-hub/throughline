# Run the interactive workspace and auto-tests

**Decision this serves:** Can a property firm's admins and employees each explore the maintenance and property measures they are allowed to see, and can ThroughLine's admin team tell quickly when the software breaks? This guide covers the [local workspace decision](../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests), the [password and isolation decision](../business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases), the [backtest and keep-alive decision](../business/decision-log.md#2026-12-20--three-backtests-before-automation-and-a-workspace-that-stays-up), the [Phase 2 monitoring decision](../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management), the [Phase 3 intake decision](../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration) and the standing [platform development rule](../platform-rule.md) and [automation backtest rule](../automation-rule.md). Everything uses fictional organizations, people and records and runs only on this computer.

**New terms.** A **server** is a program that waits for requests and answers them; here the browser asks it for pages and data. A **front end** is what runs in the browser (the page, buttons and charts in `throughline/web/`). The **back end** is the server code (`throughline/server.py`) that checks who is asking and returns only their data. An **API endpoint** is one address the front end calls for data, such as `/api/maintenance?scope=R01`. A **session variable** (environment variable) is a named setting your terminal passes to programs it starts, for example `THROUGHLINE_PORT=8800`. The [glossary](../learning/glossary.md) also explains password hashes, two-step sign-in, lockout and audit trails.

## Start the workspace

From the folder containing `README.md`, use Python 3.9+ with SQLite 3.28+ and `hashlib.scrypt` for password sign-in. The [machine guide](running-on-different-machines.md#choose-the-task) shows how to check your Python. No extra packages are required.

```sh
python3 -m throughline demo
python3 -m throughline prepare
python3 -m throughline serve
```

`demo` builds the fictional batch and `prepare` creates the inbox. The first `serve` creates the practice accounts (see below), repeats the `check` comparison, then prints an address such as `http://127.0.0.1:8765`. Open it in a browser. Use the [Automation Center](#automation-center) to load the three historical cutoffs. Press Ctrl+C in Terminal to stop. The server refuses to listen on any address other than this computer's own (127.0.0.1, ::1 or localhost). To keep it running without a Terminal window, use the [keep-alive](#keep-the-workspace-running).

## Sign in and accounts

Accounts are saved in a local accounts database, `build/throughline/accounts.sqlite`, which Git ignores. The first `serve` (or `python3 -m throughline accounts seed`) loads the [fictional organizations](../synthetic/organizations.json) and writes each account's **temporary password** to `build/throughline/practice-logins.md`, readable only by your Mac user. At first sign-in each person must choose their own password: 12 to 128 characters, not a common password and not containing the username.

| Username | Organization and role | What to verify |
|---|---|---|
| `org1.admin` | Fictional Property Group · admin | All six scopes; **Maintenance**, **Property measures**, **Alerts**, **Reports**, **Runs**, **Automation Center**, **Team and access** and **My account** tabs. R01's latest routine week shows 18 new, 11 closed, 6 open, 1 canceled and a 37.93-hour median from assignment to first visit. |
| `org1.rentals` | Same organization · employee | Only R01 and R02, including their alerts (view only). While signed in, open `http://127.0.0.1:8765/api/review?scope=A01`: the server answers 403 (not assigned to you). |
| `org1.association` | Same organization · employee | Only A01. |
| `org1.commercial` | Same organization · employee | Only C01, M01-U and M01-A; no maintenance tab because those scopes have monthly totals only. |
| `org1.analyst` | Same organization · analyst | All six scopes, read-only, plus **Reports**, where only an analyst can start a review, request corrections, verify and approve. No **Runs**, **Automation Center** or **Team and access**. |
| `org2.admin` | Second Fictional Firm · admin | Team and account controls for their own firm. No data loaded and no access to the first firm's reporting runs. |
| `org2.leasing` | Second Fictional Firm · employee | Assigned "R01" in their own firm, yet sees nothing: their organization has no database file loaded, and another organization's R01 is a different property (404). |
| `advisory.partner` | Fictional Advisory Partners · admin (`CEO`, `COO`, `CCO`, `CFO`) | **Overview**, **Operations**, **Risk & Compliance**, **Recommendations**, **Progress**, plus **Engagements**, **Packages**, **Methods**, **Incidents**, **Team and access**. Both fictional engagements; opens on **Overview**. |
| `advisory.consultant1` | Same firm · consultant (`COO`) | Assigned to ENG-101 (`Operations` starting view) until revoked; zero access to unassigned engagements. |
| `advisory.consultant2` | Same firm · consultant (`COO`) | Only ENG-201, Fictional Studio LLC (`Operations` starting view). |
| `advisory.reviewer` | Same firm · analyst (`CCO`, `CFO`) | Both engagements, read-only, plus review and approval of reports and recommendations (`Risk & Compliance` / **Overview**). |
| `operator` | ThroughLine operations · admin | **Organizations**, **Issues** and **My account**; no client rows or alerts, only monitoring and pipeline run health. |

A workspace created before [Phase 4.5](phase-4.5/README.md) lacks the consulting firm. Run `python3 -m throughline accounts add-missing`: it adds only missing accounts and writes their temporary passwords to a private file under `build/throughline/`.

**Sign-in controls.**
- Passwords are stored only as salted scrypt hashes. A wrong password and an unknown username get the same answer.
- After 5 wrong passwords an account locks for 15 minutes. Wait, or ask an admin to reset the sign-in.
- **Two-step sign-in (optional):** in **My account**, choose *Set up two-step sign-in*, enter the key into an authenticator app, then type its six-digit code. Afterwards each sign-in needs the password and a fresh code; a code works only once.
- Sessions last 60 minutes and end on sign-out, password change (other sessions), reset, disable or server restart.

**Admin tasks.**
- An **organization admin** adds employees or analysts, ticks the properties each one sees, resets an employee's sign-in (new temporary password, two-step turned off) and disables or re-enables accounts. Each new temporary password is shown once on screen.
- An **operator admin** creates organizations with their first admin and resets an organization admin's sign-in. New organizations have no data until a separately approved intake step loads it.
- Every sign-in, failure, reset, assignment and new account goes into an append-only **audit trail**. Organization admins see their own organization's entries; operators see all.

**Locked out of every admin account?** From Terminal on this computer:

```sh
python3 -m throughline accounts list
python3 -m throughline accounts reset operator
```

`reset` prints a new temporary password once and turns off that account's two-step sign-in.

**Try it together.** As `org1.admin`, open **Team and access**, untick R02 for the rental coordinator and save. Stop and restart the server, sign in as `org1.rentals`: R02 is still gone, because assignments are saved.

**What you can do on each page.** Pick a property and urgency, choose which step of the repair to chart, hover or tab to a bar for counts and coverage, sort the weekly table by any column, and switch **Records as of** to an earlier delivery. Withheld means the group is too small to show safely; unknown means the record is missing. Neither is zero.

## Automation Center

Use the [Phase 1 testing checklist](phase-1/README.md) to compare your run with the saved failure and recovery screenshots.

**Question for the firm's admin:** Is the latest report ready to review, or does a step need attention? Sign in as `org1.admin`. Under the [Phase 1 decision](../business/decision-log.md#2026-12-20--phase-1-fictional-reporting-automation), this is the only fictional firm with prepared deliveries. The server checks both the role and the firm for every request.

1. Open **Automation Center → Run now**. Watch **Backtest 3 times → Check exports → Update history → Build reports → Verify reports → Refresh timeline**. The server finishes the job even if you leave the tab. A second start is refused while it runs.
2. Open **Run history → Details** for the stop point, cutoff when known, result, next step and the three backtests. Filter the latest 50 attempts by result. The browser shows local times. Each row is one attempt; **New deliveries** counts accepted cutoffs added in that attempt, not requests or events.
3. On **Successful**, select **Review maintenance →**, then **R01**. The last verified cutoff is October 5, 2026, exclusive. Look for **37.93 hours**, 11 known waits out of 11 closures for the September 28 week. Review the open work too. The workflow does not approve findings or send reports.
4. **Incomplete** means required files are missing or the process stopped unexpectedly. **Failed** means a check or operation failed. The last successful run stays visible. Correct the cause before choosing **Retry workflow**. Never edit the checks to force success. Try a [failure and recovery in a disposable folder](property-backend.md#practice-a-failure-and-retry).

**Three backtests before every run.** Under the [automation backtest rule](../automation-rule.md), each run first replays the whole workflow three times in disposable copies: from an empty archive, from a copy of today's saved history, and once more on that copy. Each must pass the worked answers; the second must leave earlier reports unchanged, the third must add nothing, and all three must produce the same reports. Only then does the live run start, and it may publish only those same reports. If a backtest fails, the run shows **Failed** or **Incomplete** at **Backtest 3 times**, says which backtest stopped and why, and the real history and reports stay exactly as they were. A run takes about 8 seconds instead of 2. There is no switch to skip the backtests.

From Terminal, `python3 -m throughline automate` runs the same workflow and prints each backtest. `python3 -m throughline automate --status` shows the recent attempts in UTC. Both use the same local run history, separate from the account audit trail and the operator's **Issues** panel. The auto-test timer runs software checks only.

## Runs: intake, validation and the whole pipeline

**Question for the firm's admin:** Did this week's exports arrive complete and consistent, and if not, what must the client fix? Under the [Phase 3 decision](../business/decision-log.md#2026-12-21--phase-3-fictional-data-intake-validation-and-run-orchestration), each organization has a local intake folder, `intake/incoming/` inside its data folder. Put each delivery's export files in their own folder there. Nothing is uploaded from another computer.

```sh
python3 -m throughline intake prepare
python3 -m throughline run
python3 -m throughline intake status
```

`intake prepare` places three fictional messy deliveries (a FixDesk work-order CSV, a leasing and occupancy workbook and a semicolon rent CSV) in the intake folder. `run`, or **Runs → Run the pipeline**, then runs six stages: **Find deliveries → Map and validate → Backtest 3 times → Build and verify reports → Monitor KPIs → Issue report**.

- **Map and validate** screens original CSV and workbook fields under [TL-GOV-006](../agents/governance/policies-agent.md) before selecting columns. For a restricted or unscreenable delivery, only the sanitized note goes to `intake/quarantine/`. Remove the original from `intake/incoming/`, correct it at the source and retry. A policy refusal stops reporting and monitoring. Backups wait until all incoming folders are clear.
- The firm's [mapping](../synthetic/mappings/FICTIONAL.json) translates the exports. A delivery that fails validation is **held whole**. Other held files move to `intake/quarantine/` with `WHY-HELD.md`. The Runs tab lists reasons and fixes. A blank stays unknown. The [intake limits](../business/decision-log.md#2026-12-21--phase-3-intake-limits) hold an export over 50 MB or 1,000,000 rows, a delivery whose latest work-order activity is more than 7 days before its cutoff, a delivery arriving out of order and a resubmission that differs from accepted history.
- An accepted delivery is written in the standard layout into `inbox/`, and the existing importer and the reporting and monitoring workflows take it from there, each with its own three backtests. On this workspace the three cutoffs were already loaded from the pinned deliveries, so the practice deliveries are recognized as **Already accepted** and nothing is loaded twice.
- Each run records its deliveries, code, mapping, rule and engine versions, each stage's result and time, and the outcome. A second run for the same organization is refused while one is going. A run stopped part-way is marked **Interrupted**, and the next run finishes the job. A failure leaves the last verified reports and alerts as they were.
- Only an organization's admin sees its Runs tab. Employees see none. Operators see stage results and timings under **Issues → Run health by organization**, without delivery names, reasons or figures. A held or failed run also writes a device-only issue report to the report folder's `runs/` folder, with reason codes only.
- Record review or correction minutes against a delivery in the **Deliveries** table. They are kept per delivery and step, never per person, and shown apart from processing time.

The [Phase 3 checklist](phase-3/README.md) walks through a held delivery, the stage details and the release check.

## Alert Center

Use the [Phase 2 testing checklist](phase-2/README.md) for a step-by-step check of detection, failure and recovery.

**Question for the firm:** Which measures changed enough, or are missing enough, to need a closer look this week, and which need no action? Under the [Phase 2 decision](../business/decision-log.md#2026-12-21--phase-2-fictional-kpi-monitoring-and-alert-management), monitoring reads only the verified dated reports, applies the [fictional monitoring rules](../synthetic/monitoring-rules.json) and records what it finds in the organization's own folder. It works without AI or any outside service.

**New terms.** A **rule** is a fixed test such as "every one of the last four weekly medians is above every one of the four before them." A **baseline** is the earlier range a period is compared with. An **alert** is a check that needs a person: an *operational problem* (a rule found an adverse change), *missing information* (a gap holds the comparison) or a *withheld result* (a group under five). *No action needed* is recorded too, so silence is evidence rather than an absence of checking. A **lifecycle** is the set of states an alert moves through. The [glossary](../learning/glossary.md) explains these and the other Phase 2 terms.

1. **Open the Alerts tab.** Six summary cards count active alerts, high priority, operational problems, missing information, withheld results and the checks that need no action. Select a card to filter. Filter by status, priority, type, property, KPI and the cutoff range, or search by title. Sort any column. The address bar keeps your filters, so a view can be reopened on this computer.
2. **Open an alert.** Each one shows what happened, where and when, the current value, the historical baseline and the change; why the rule fired; the calculation, source, completeness and limitations; possible explanations labeled as hypotheses; recommended investigation steps; and which measure to review next. The chart shows the series at that cutoff, with unknown and withheld periods hatched, never drawn as zero. Pick an earlier cutoff to see the evidence exactly as it was recorded then.
3. **Manage it (organization admin only).** Acknowledge, start a review, resolve or reopen, change the priority or add a note. Resolving needs a reason and a note. Every change goes into the alert's audit trail with the person and time. **Resolving records that the review is finished; it does not show that the business outcome improved.** If a later cutoff detects the same condition, monitoring reopens the alert.
4. **Monitoring runs.** Choose **Run monitoring now**, or let a successful run in the [Automation Center](#automation-center) start it. Watch **Backtest 3 times → Check verified reports → Evaluate rules → Update alerts → Verify alert history**. The view also shows processing, backtest, first-review, resolution and correction times for the process as a whole, never for a person.
5. **Rules.** Turn a rule on or off, set its priority for each type, or adjust its settings within the limits in the rule file. These are exercise settings for fictional records, not business targets. Each change is logged, applies at the next run and never rewrites evidence already recorded.

**Worked answers at the October 5 cutoff.** R01 shows a sustained increase in first-visit waits (37.93 hours in the week of September 28; 32 of 75 routine repairs still open in the recent four weeks against 22 of 67 before). R02's comparison is held for insufficient reporting coverage (7 of 8 weekly medians) and its July rent collection is unknown, not zero. A01's comparison is held because only 4 of 8 weekly medians are reportable. R01's occupancy needs no action. The [expected results](../synthetic/expected-results.md#fictional-monitoring-checks) list every check.

**Who sees what.** The organization admin sees and manages every alert for the organization. Employees see alerts only for their assigned properties and cannot change them; another property's alert answers 403. Another organization's users see none of these alerts. Operators see only whether monitoring ran, where it stopped and how long it took, in **Issues → KPI monitoring runs**, never the alerts or records. The server enforces each limit.

**Three backtests, again.** Monitoring is an automation, so under the [automation backtest rule](../automation-rule.md) each run first replays itself three times in disposable copies: from an empty alert history (which must find the worked answers), from a copy of today's alerts (which must keep every recorded piece of evidence and every status a person set) and once more on that copy (which must add nothing). If one fails, the live run does not start and the alert history stays exactly as it was. Repeating a successful run adds no duplicate alerts.

From Terminal, `python3 -m throughline monitor` runs the same workflow and lists the alerts. `python3 -m throughline monitor --status` shows recent runs and the current alerts without starting one. `python3 -m throughline automate` runs monitoring after a successful reporting run.

## Verify this finding

The [Phase 2.5 decision](../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity) lets anyone check a number before acting on it. Every weekly figure, monthly measure, eight-week comparison and alert check has a **Verify this finding** button. The server confirms you may see that property, rebuilds the result from the verified dated report and shows the source and its layout, the cutoff, the calculation and rule versions, counts of known, missing and withheld observations, numerators and denominators, the baseline, limitations and when it was checked. It never shows individual requests, people or free text. If the saved report no longer matches its history, it answers **Finding held** instead of a number.

Each alert also opens with **In plain language**: what happened, why it deserves attention, how reliable it is, what evidence supports it, what is missing, what to investigate, what decision stays with the business and what to measure afterward. If a newer verified report has not been checked by monitoring yet, the Alerts tab says the results are outdated.

From Terminal, `python3 -m throughline.validation` checks the calculations and rules against answers worked out by hand, and `python3 -m throughline.recovery` damages and restores a disposable fictional firm. The [Phase 2.5 checklist](phase-2.5/README.md) walks through both, and the [integrity assessment](phase-2.5/integrity-assessment.md) records the results and limits.

## Back up the workspace

By [founder decision](../business/decision-log.md#2026-12-21--on-demand-verified-backup), backups run only when you run them. Plug in an encrypted drive, then:

```sh
python3 -m throughline backup create --to "/Volumes/YOUR ENCRYPTED DRIVE/ThroughLine"
```

The command waits for no reporting or monitoring run to be active, copies every database safely while the server stays up, compares the copy with the workspace, rebuilds every dated report from it and writes a manifest. It refuses a folder inside the project. It also copies the Phase 3 intake and run records (`intake.sqlite`, `orchestrator.sqlite` and the `intake` folder) and every engagement folder, whose reports it rebuilds and compares as well. It leaves out `practice-logins.md` and issue reports. `backup verify FOLDER` checks a backup later; `backup restore FOLDER --into NEW_FOLDER` restores into a new empty folder and never overwrites the workspace. Details and measured times are in the [pre-production checklist](phase-2.5/pre-production-checklist.md#on-demand-backup-approved).

## Reports: management reports and analyst review

The **Reports** tab turns verified reports and recorded alerts into a versioned management report ([Phase 4 guide](phase-4/README.md)). It calculates nothing new.

- **Organization admin:** choose a cutoff and press **Generate draft**. Three backtests run first; the same inputs never make a second version. Then **Send for review**, and later **Archive**.
- **Analyst:** **Start review**, **Request corrections** (a note is required), **Mark verified** and **Approve**. Approval reruns the checks and is refused if the evidence changed. Nobody approves their own draft.
- **Analysts** can also add **analyst notes**, for the whole report or one finding. Only the admin and analysts see them; they sit beside the report and never change it.
- **Recommendation records** have a permanent number, versions, a decision owner at the client and an expected benefit labeled a hypothesis. They reach the briefing only after someone other than the author reviews them.
- **Employees and operators** have no Reports tab.
- A workspace whose practice accounts were created before Phase 4 has no analyst yet: as `org1.admin`, open **Team and access**, add a member with the role **Analyst**, and give them the temporary password shown once.

Each report groups findings as **Attention required**, **Insufficient information** or **No action indicated**, shows counts with every rate and keeps percentage points apart from relative change. Every finding has **Verify this finding**. Record preparation, review or correction minutes for a version; they are kept per version and activity, never per person. **Print** gives a printable copy. An approved version never changes; a correction is a new version with a category and a reason ([policy](phase-4.5/README.md#7-corrections-and-disclosure-incidents)). **One-page briefing** condenses a version for the person who decides, and each measure shows its direction and target status separately.

## Engagements: a consulting firm's clients

```sh
python3 -m throughline engagements demo
python3 -m throughline engagements status
```

`demo` builds two fictional services clients in their own folders, `build/throughline/engagements/ENG-101` and `ENG-201`, and takes the first from exports to an outcome check. `engagements prepare` only places the exports, so you can press **Load and check exports** yourself. Running either again changes nothing already accepted. In a workspace finished before the scope feature existed, `demo` adds the fictional scope records once. It also moves ENG-201 to a chosen package once, unless a person has already recorded something there.

As `advisory.partner`, `advisory.consultant1`, or `advisory.reviewer`, the workspace opens to the five primary advisor tabs (**Overview**, **Operations**, **Risk & Compliance**, **Recommendations**, and **Progress**) personalized to each account's server-assigned responsibilities (`CEO`, `COO`, `CCO`, `CFO` — editable by an organization admin via `PUT /api/org/responsibilities` without separate accounts). Every figure traces directly to the engagement's verified SQLite ledgers (`services.sqlite`, `scope.sqlite`, `reports.sqlite`, `outcomes`), with a **Plain English / Detailed analysis** toggle, category-only operational workload bars (never per person), COO↔CCO shared-finding links, 7-part progress records, and an **A+ Larger text** accessibility toggle in the header.

Open **Engagements** for the full Phase 4.5 tools: **Overview** shows the datasets, findings, client targets and consultant access. **Scope and goals** holds the signed kickoff page, what is delivered and left, which requests are extra, which package would have covered them, the hours they took, and the client's current state, goal and gap ([details](phase-4.5/README.md#9-scope-and-goals)). **Reports and briefing** works like the Reports tab above, for one engagement. **Outcome check** compares what was expected with what happened. **Packages** compares what each package includes and leaves out, and adds up hours on extra requests for the firm. **Methods** lists the reusable definitions and steps. **Incidents** lists access errors, what is still to be done and whether the client was told the same day. The [Phase 4.5 guide](phase-4.5/README.md) explains each part, and the [walkthrough](phase-4.5/demo-walkthrough.md) shows it in five minutes.

## Capabilities and the registry

Every feature of this workspace is a registered capability with its own specification under the [agent rule](../agent-rule.md). See the [registry](../agents/agent-registry.md) and the [Phase 3.5 checklist](phase-3.5/README.md).

```sh
python3 -m throughline capabilities check
```

Expect `Capability registry: OK · 38 capabilities (35 operational, 3 proposed)`. The check also runs in the documentation check, the auto-test and the release, so an unregistered route, module or command blocks a release. The capability gateway is read-only, acts as the person who is signed in and is used only in tests; no MCP server runs.

## Release new code

```sh
python3 -m throughline release
```

New code reaches the running workspace only through this check. It runs the full unit and acceptance suite, the documentation checks and three backtests: reporting and monitoring on a disposable copy of the live workspace, then the whole intake pipeline on a fresh fictional firm. If all pass, the code is copied to `build/release/`, and the keep-alive restarts the server it started from that release within one check. If any fail, the release is blocked, the running server is left alone and a report is written to the report folder's `releases/` folder on this Mac. There is no option to skip a check. Without a release, the keep-alive runs the server from the project folder as before.

## Keep the workspace running

**Question for the admin team:** Is the workspace up right now, and if it went down, when and why? The [keep-alive](../throughline/keepalive.py) watches `http://127.0.0.1:8765/api/health` every 10 seconds.

```sh
python3 -m throughline keepalive install
python3 -m throughline keepalive status
```

- **On a Mac, `install`** adds a login agent (a small definition in `~/Library/LaunchAgents` that macOS runs when you sign in). It starts the keep-alive now and at every login, and macOS starts the keep-alive again if it stops. macOS may show a notice that a background item was added. Remove it with `python3 -m throughline keepalive uninstall`. On another computer, run `python3 -m throughline keepalive run` in a Terminal window that stays open.
- **Nothing listening:** it starts the server right away, with the same `THROUGHLINE_*` settings.
- **Not answering:** it waits for **3 failed checks in a row** (about 30 seconds) so a slow moment is not an outage. If it started that server, it stops and restarts it. If another program holds the port, it records that and never stops someone else's program.
- **Crashes in a row:** each new start waits longer (10 seconds, then up to 5 minutes), so a broken setting cannot spin. After 10 healthy minutes it restarts immediately again.
- **Older code:** it notes when the running server uses older code than the current release (or the project folder, before the first release). Run `python3 -m throughline release` to apply an update.
- **A new release:** after `release` passes, it restarts the server it started, now from the new release. If it did not start the running server, it records that and leaves it alone.
- **Where to look:** sign in as `operator` and open **Issues → Is the workspace up?**, or run `keepalive status`. Records stay on this device in `build/throughline/issues/uptime/`: `status.json`, `events.jsonl`, `keeper.log` and `server.log`.

It works only while this Mac is on and you are signed in. It is not hosting, backups or outside monitoring, and it sends no notifications. (KPI alerts live only in the Alert Center.) It never changes data or reports, so it needs no backtest.

## How organizations are kept apart

Each fictional organization's figures sit in its own data folder and database file, named in the accounts database. The server finds that folder from the signed-in user's organization, never from anything in the request. Each consulting engagement has its own folder and databases too, and the server checks the person's open grant before it opens one. Dashboard queries open the file read-only and refuse any attempt to attach another database file. The separate importer writes only the fixed fictional history. The accounts database itself refuses an assignment filed under another organization. Inside one organization, the server removes every property an employee is not assigned before it sends anything.

## Settings from session variables

Set a variable for one Terminal session, or copy [the example settings](../.env.example) to `.env` (ignored by Git). A variable set in the session wins over `.env`.

```sh
export THROUGHLINE_PORT=8800
export THROUGHLINE_AUTOTEST_MINUTES=60
python3 -m throughline serve
```

| Variable | Default | Meaning |
|---|---|---|
| `THROUGHLINE_HOST` | `127.0.0.1` | Loopback address only. Any other address is refused until deployment is approved. |
| `THROUGHLINE_PORT` | `8765` | Port to listen on (1024–65535; 0 picks a free port). |
| `THROUGHLINE_DATA` | `build/throughline` | Data root for the reporting commands and workspace. Each organization's folder is resolved inside it. Account and issue paths default to this root unless set separately. |
| `THROUGHLINE_ACCOUNTS` | `build/throughline/accounts.sqlite` | Saved organizations, users, assignments and audit trail. |
| `THROUGHLINE_DIRECTORY` | `synthetic/organizations.json` | Fictional organizations loaded once into a new accounts database. |
| `THROUGHLINE_SESSION_MINUTES` | `60` | Sign-in length (5–720). |
| `THROUGHLINE_AUTOTEST_MINUTES` | `0` (off) | Run the auto-tests every N minutes (at least 5) while the server runs. |
| `THROUGHLINE_REPORT_DIR` | `build/throughline/issues` | Where issue reports are written. |
| `THROUGHLINE_VERIFY_ON_START` | `1` | Repeat the `check` comparison before serving. |

## Run the auto-tests

```sh
python3 -m throughline autotest
```

One command runs the [workspace tests](../tests/test_server.py), [intake tests](../tests/test_intake.py), [run tests](../tests/test_orchestrator.py), [release tests](../tests/test_release.py), [reporting automation tests](../tests/test_automation.py), [keep-alive tests](../tests/test_keepalive.py), [monitoring tests](../tests/test_monitoring.py), [trust tests](../tests/test_trust.py), [report tests](../tests/test_reports.py), [engagement tests](../tests/test_engagements.py), [scope tests](../tests/test_scope.py), [package tests](../tests/test_packages.py), batch and history checks, December hand-calculated example and documentation checker. Further checks run the real code in disposable folders: **Independent KPI and monitoring answers** compares the engines with hand-worked answers; **Recovery: reject damage, verify restore and retry** runs the [recovery exercise](phase-2.5/recovery-exercise.md); **Backup: verified copy, damaged backup refused, restore** runs the backup commands on a disposable firm; **Automation: three backtests before every run** passes a clean run, then edits a delivery and confirms the backtests block the live run with the real files untouched; **Monitoring: worked answers, access, restart and a broken report** finds the six worked alerts, adds none on a repeat, keeps an acknowledgment after a restart, refuses an employee another property, then changes a verified report and confirms the backtests stop the run with the alert history untouched; **Intake and runs: messy exports, held delivery, repeat, one run at a time** takes three messy deliveries through the whole pipeline to the six worked alerts, adds nothing on a repeat, holds a renamed column with nothing loaded, refuses a second run and checks who sees the Runs tab; **Engagements: worked answers, isolation, revocation and a mismatched export** builds both fictional services clients, opens the briefing and outcome check, confirms an extra request stays not agreed, names the package that covers it and adds its hours, and the goal view shows the 0.34-point gap, refuses another consultant and another organization, confirms that revoking access ends the session and holds an invoice that disagrees with the P&L; **Release: failed checks block the release; the old workspace keeps running** fails a release on purpose and confirms the server keeps running, then passes one and confirms the keep-alive restarts its own server from the new release; **Keep-alive: restarts the server and reports outages** starts a stopped server, restarts it after a crash and reports a port that stops answering. It then starts a private copy of the server **with its own throw-away practice accounts**, so your accounts are never changed. Live checks cover page security headers and table layout, the R01 known answer, reconciled totals, reporting workflow access, alert access for each role, **Verify this finding** limits, passwords and lockout, forced password change, two-step codes and reuse, role and organization limits, saved assignments after restart, operator tools and uptime, refused input, available property views, management reports by role and response time. Expect `PASS: 37 passed, 0 failed, 0 skipped` after verifying all three cutoffs. It takes about 10 minutes, or longer in Low Power Mode; the unit tests may run for up to 30 minutes, as in the release check. `--url http://127.0.0.1:8765` checks a server you already started, but only with checks that need no account; `--no-server` skips those live probes.

**Where the admin team sees issues.** Each run writes a dated `.json` and `.md` file plus `latest.json` and `latest.md` to the report folder, keeping the latest 50 runs. Sign in as `operator` and open **Issues** to read the latest result, failed checks with their evidence and the command to reproduce each one, or to start a run. By founder decision, reports stay on this device; nothing is emailed or posted.

**Check the checker.** A passing suite only proves what it tests. The [report tests](../tests/test_server.py) feed in a deliberately broken and a crashing check and confirm both appear as issues. While building sign-in, the auto-test caught a real bug: failed attempts were never counted, so accounts could not lock. Before relying on a run, open `latest.md` and confirm it names the current commit.

## Limits

These are practice accounts for fictional organizations on one computer. There is no email or text delivery of codes or resets, no recovery codes and no single sign-on. Separate database files keep organizations' queries apart; they are not encryption and do not protect against someone with access to the computer. Employee limits inside an organization are enforced by the application. The server is not hardened for a network. The keep-alive keeps it running on this computer only. It is not the [subscriber platform](../business/mvp-skeleton.md#after-the-pilot) and does not authorize client data, hosting, backups, deployment or a delivery channel.
