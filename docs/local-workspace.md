# Run the interactive workspace and auto-tests

**Decision this serves:** Can a property firm's admins and employees each explore the maintenance and property measures they are allowed to see, and can ThroughLine's admin team tell quickly when the software breaks? This guide covers the [local workspace decision](../business/decision-log.md#2026-12-20--local-interactive-workspace-organization-roles-and-auto-tests) and the standing [platform development rule](../platform-rule.md). Everything uses fictional organizations, people and records and runs only on this computer.

**New terms.** A **server** is a program that waits for requests and answers them; here the browser asks it for pages and data. A **front end** is what runs in the browser (the page, buttons and charts in `throughline/web/`). The **back end** is the server code (`throughline/server.py`) that checks who is asking and returns only their data. An **API endpoint** is one address the front end calls for data, such as `/api/maintenance?scope=R01`. A **session variable** (environment variable) is a named setting your terminal passes to programs it starts, for example `THROUGHLINE_PORT=8800`.

## Start the workspace

From the folder containing `README.md`, with Python 3.9+ (no installs needed):

```sh
python3 -m throughline demo
python3 -m throughline prepare
python3 -m throughline ingest
python3 -m throughline serve
```

`demo` builds the fictional batch; `prepare` and `ingest` add the three historical cutoffs so you can switch dates in the workspace. `serve` first repeats the `check` comparison, then prints an address such as `http://127.0.0.1:8765`. Open it in a browser. Press Ctrl+C in Terminal to stop. The server refuses to listen on any address other than this computer's own (127.0.0.1, ::1 or localhost).

## Sign in as each role

The sign-in screen lists the [fictional organizations](../synthetic/organizations.json). There are no passwords: this is a practice step, **not authentication**.

| Fictional user | Organization and role | What to verify |
|---|---|---|
| Org admin | Fictional Property Group · admin | All six scopes; **Maintenance**, **Property measures** and **Team and access** tabs. R01's latest routine week shows 18 new, 11 closed, 6 open, 1 canceled and a 37.93-hour median from assignment to first visit. |
| Rental coordinator | Same organization · employee | Only R01 and R02. While signed in, open `http://127.0.0.1:8765/api/review?scope=A01`: the server answers 403 (not allowed). |
| Association manager | Same organization · employee | Only A01. |
| Commercial and mixed-use manager | Same organization · employee | Only C01, M01-U and M01-A; no maintenance tab because those scopes have monthly totals only. |
| Leasing employee | Second Fictional Firm · employee | Assigned "R01" in their own firm, yet sees nothing: another organization's R01 is a different property. |
| Operator admin | ThroughLine operations · admin | Only the **Issues** panel and server settings; no client rows. |

**Try it together.** As the org admin, open **Team and access**, untick R02 for the rental coordinator and save. Sign in as the rental coordinator: R02 has gone. Restarting the server restores the [file's assignments](../synthetic/organizations.json).

**What you can do on each page.** Pick a property and urgency, choose which step of the repair to chart, hover or tab to a bar for counts and coverage, sort the weekly table by any column, and switch **Records as of** to an earlier delivery. Withheld means the group is too small to show safely; unknown means the record is missing. Neither is zero.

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
| `THROUGHLINE_DATA` | `build/throughline` | Folder holding `fictional.sqlite` and `history.sqlite`. |
| `THROUGHLINE_DIRECTORY` | `synthetic/organizations.json` | Fictional organizations, members and assignments. |
| `THROUGHLINE_SESSION_MINUTES` | `60` | Sign-in length (5–720). Sessions also end when the server stops. |
| `THROUGHLINE_AUTOTEST_MINUTES` | `0` (off) | Run the auto-tests every N minutes (at least 5) while the server runs. |
| `THROUGHLINE_REPORT_DIR` | `build/throughline/issues` | Where issue reports are written. |
| `THROUGHLINE_VERIFY_ON_START` | `1` | Repeat the `check` comparison before serving. |

## Run the auto-tests

```sh
python3 -m throughline autotest
```

One command runs the [unit and acceptance tests](../tests/test_server.py), the batch and history checks, the December hand-calculated example and the documentation checker. It then starts a private copy of the server and checks it live: the R01 known answer, totals that reconcile, each role's limits, isolation between organizations, refused bad input and response time. Use `--url http://127.0.0.1:8765` to check a server you already started, or `--no-server` to skip the live checks. Expect `PASS: 18 passed, 0 failed, 0 skipped` once history is loaded.

**Where the admin team sees issues.** Each run writes a dated `.json` and `.md` file plus `latest.json` and `latest.md` to the report folder, keeping the latest 50 runs. Sign in as the operator admin and open **Issues** to read the latest result, failed checks with their evidence and the command to reproduce each one, or to start a run. By founder decision, reports stay on this device; nothing is emailed or posted.

**Check the checker.** A passing suite only proves what it tests. The [report tests](../tests/test_server.py) feed in a deliberately broken and a crashing check and confirm both appear as issues. Before relying on a run, open `latest.md` and confirm it names the current commit.

## Limits

The workspace is a fictional exercise. Sign-in has no passwords; assignments are kept in memory; access is enforced by the application, not the database; and the server is not hardened for a network. It is not the [subscriber platform](../business/mvp-skeleton.md#after-the-pilot) and does not authorize client data, deployment or a delivery channel.
