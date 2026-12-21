# Run the interactive workspace and auto-tests

**Decision this serves:** Can a property firm's admins and employees each explore the maintenance and property measures they are allowed to see, and can ThroughLine's admin team tell quickly when the software breaks? This guide covers the [local workspace decision](../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests), the [password and isolation decision](../business/decision-log.md#2026-12-20--password-sign-in-saved-accounts-and-per-organization-databases) and the standing [platform development rule](../platform-rule.md). Everything uses fictional organizations, people and records and runs only on this computer.

**New terms.** A **server** is a program that waits for requests and answers them; here the browser asks it for pages and data. A **front end** is what runs in the browser (the page, buttons and charts in `throughline/web/`). The **back end** is the server code (`throughline/server.py`) that checks who is asking and returns only their data. An **API endpoint** is one address the front end calls for data, such as `/api/maintenance?scope=R01`. A **session variable** (environment variable) is a named setting your terminal passes to programs it starts, for example `THROUGHLINE_PORT=8800`. The [glossary](../learning/glossary.md) also explains password hashes, two-step sign-in, lockout and audit trails.

## Start the workspace

From the folder containing `README.md`, use Python 3.9+ with SQLite 3.28+ and `hashlib.scrypt` for password sign-in. The [machine guide](running-on-different-machines.md#choose-the-task) shows how to check your Python. No extra packages are required.

```sh
python3 -m throughline demo
python3 -m throughline prepare
python3 -m throughline serve
```

`demo` builds the fictional batch and `prepare` creates the inbox. The first `serve` creates the practice accounts (see below), repeats the `check` comparison, then prints an address such as `http://127.0.0.1:8765`. Open it in a browser. Use the [Automation Center](#automation-center) to load the three historical cutoffs. Press Ctrl+C in Terminal to stop. The server refuses to listen on any address other than this computer's own (127.0.0.1, ::1 or localhost).

## Sign in and accounts

Accounts are saved in a local accounts database, `build/throughline/accounts.sqlite`, which Git ignores. The first `serve` (or `python3 -m throughline accounts seed`) loads the [fictional organizations](../synthetic/organizations.json) and writes each account's **temporary password** to `build/throughline/practice-logins.md`, readable only by your Mac user. At first sign-in each person must choose their own password: 12 to 128 characters, not a common password and not containing the username.

| Username | Organization and role | What to verify |
|---|---|---|
| `org1.admin` | Fictional Property Group · admin | All six scopes; **Maintenance**, **Property measures**, **Automation Center**, **Team and access** and **My account** tabs. R01's latest routine week shows 18 new, 11 closed, 6 open, 1 canceled and a 37.93-hour median from assignment to first visit. |
| `org1.rentals` | Same organization · employee | Only R01 and R02. While signed in, open `http://127.0.0.1:8765/api/review?scope=A01`: the server answers 403 (not assigned to you). |
| `org1.association` | Same organization · employee | Only A01. |
| `org1.commercial` | Same organization · employee | Only C01, M01-U and M01-A; no maintenance tab because those scopes have monthly totals only. |
| `org2.admin` | Second Fictional Firm · admin | Team and account controls for their own firm. No data loaded and no access to the first firm's reporting runs. |
| `org2.leasing` | Second Fictional Firm · employee | Assigned "R01" in their own firm, yet sees nothing: their organization has no database file loaded, and another organization's R01 is a different property (404). |
| `operator` | ThroughLine operations · admin | **Organizations**, **Issues** and **My account**; no client rows. |

**Sign-in controls.**
- Passwords are stored only as salted scrypt hashes. A wrong password and an unknown username get the same answer.
- After 5 wrong passwords an account locks for 15 minutes. Wait, or ask an admin to reset the sign-in.
- **Two-step sign-in (optional):** in **My account**, choose *Set up two-step sign-in*, enter the key into an authenticator app, then type its six-digit code. Afterwards each sign-in needs the password and a fresh code; a code works only once.
- Sessions last 60 minutes and end on sign-out, password change (other sessions), reset, disable or server restart.

**Admin tasks.**
- An **organization admin** adds employees, ticks the properties each one sees, resets an employee's sign-in (new temporary password, two-step turned off) and disables or re-enables accounts. Each new temporary password is shown once on screen.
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

1. Open **Automation Center → Run now**. Watch **Check exports → Update history → Build reports → Verify reports → Refresh timeline**. The server finishes the job even if you leave the tab. A second start is refused while it runs.
2. Open **Run history → Details** for the stop point, cutoff when known, result and next step. Filter the latest 50 attempts by result. The browser shows local times. Each row is one attempt; **New deliveries** counts accepted cutoffs added in that attempt, not requests or events.
3. On **Successful**, select **Review maintenance →**, then **R01**. The last verified cutoff is October 5, 2026, exclusive. Look for **37.93 hours**, 11 known waits out of 11 closures for the September 28 week. Review the open work too. The workflow does not approve findings or send reports.
4. **Incomplete** means required files are missing or the process stopped unexpectedly. **Failed** means a check or operation failed. The last successful run stays visible. Correct the cause before choosing **Retry workflow**. Never edit the checks to force success. Try a [failure and recovery in a disposable folder](property-backend.md#practice-a-failure-and-retry).

From Terminal, `python3 -m throughline automate` runs the same workflow. `python3 -m throughline automate --status` shows the recent attempts in UTC. Both use the same local run history, separate from the account audit trail and the operator's **Issues** panel. The auto-test timer runs software checks only.

## How organizations are kept apart

Each fictional organization's figures sit in its own data folder and database file, named in the accounts database. The server finds that folder from the signed-in user's organization, never from anything in the request. Dashboard queries open the file read-only and refuse any attempt to attach another database file. The separate importer writes only the fixed fictional history. The accounts database itself refuses an assignment filed under another organization. Inside one organization, the server removes every property an employee is not assigned before it sends anything.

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

One command runs the [workspace tests](../tests/test_server.py), [reporting automation tests](../tests/test_automation.py), batch and history checks, December hand-calculated example and documentation checker. It then starts a private copy of the server **with its own throw-away practice accounts**, so your accounts are never changed. Live checks cover page security headers and table layout, the R01 known answer, reconciled totals, reporting workflow access, passwords and lockout, forced password change, two-step codes and reuse, role and organization limits, saved assignments after restart, operator tools, refused input, available property views and response time. Expect `PASS: 23 passed, 0 failed, 0 skipped` after verifying all three cutoffs. `--url http://127.0.0.1:8765` checks a server you already started, but only with checks that need no account; `--no-server` skips those live probes.

**Where the admin team sees issues.** Each run writes a dated `.json` and `.md` file plus `latest.json` and `latest.md` to the report folder, keeping the latest 50 runs. Sign in as `operator` and open **Issues** to read the latest result, failed checks with their evidence and the command to reproduce each one, or to start a run. By founder decision, reports stay on this device; nothing is emailed or posted.

**Check the checker.** A passing suite only proves what it tests. The [report tests](../tests/test_server.py) feed in a deliberately broken and a crashing check and confirm both appear as issues. While building sign-in, the auto-test caught a real bug: failed attempts were never counted, so accounts could not lock. Before relying on a run, open `latest.md` and confirm it names the current commit.

## Limits

These are practice accounts for fictional organizations on one computer. There is no email or text delivery of codes or resets, no recovery codes and no single sign-on. Separate database files keep organizations' queries apart; they are not encryption and do not protect against someone with access to the computer. Employee limits inside an organization are enforced by the application. The server is not hardened for a network. It is not the [subscriber platform](../business/mvp-skeleton.md#after-the-pilot) and does not authorize client data, hosting, backups, deployment or a delivery channel.
