# Run a fictional property review

**Decision for the manager:** Should we follow up sooner after a routine repair is assigned? Start with the time to the first recorded visit. Check how much work is still open and how often repairs reopen before suggesting a change.

This is a [fictional development exercise](../business/decision-log.md#2026-12-20--fictional-property-reporting-backend) for Richard and Lloyd. The **backend** is the code that turns records into checked numbers. Python generates the records, checks them and builds the report. SQL (Structured Query Language) expresses the calculations. SQLite runs those queries in a single file on your computer.

## First run on each Mac

Use Terminal in the folder containing `README.md` and `throughline`. On the first Mac, `cd "$HOME/Documents/Default Project"` opens that folder. You need Python 3.9 or newer with SQLite 3.28 or newer. The [machine guide](running-on-different-machines.md) covers another location, sharing a saved version and Windows (`py -3` instead of `python3`).

```sh
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline review R01
open build/throughline/index.html
```

`-m` asks Python to run a module. Here it starts the [command handler](../throughline/__main__.py). `demo` builds a fresh set of fictional files. `check` compares it with a second build in a temporary folder. `review R01` checks the files again and runs a [read-only query](../throughline/sql/review.sql). On any system you can double-click `build/throughline/index.html` instead of using `open`. Everything runs offline.

**First checkpoint.** Expect 1,143 requests, 5,816 event rows and 5,796 loaded events after removing 20 identical copies. The last line of `demo` points to the report. The first data row of `review R01` should be:

```text
week       | requests | closed | open | canceled | reopened | visit_times | median_h | p90_h
2026-09-28 | 18       | 11     | 6    | 1        | 3        | 11          | 37.93    | 43.6
```

## Read the report together

1. **Richard: explain R01.** Select residential rentals. For the week starting September 28, 11 closed + 6 open + 1 canceled = 18 new repairs. Three reopened at least once; those requests are already counted. All 11 closures have a known wait. The median, or middle wait, is 37.93 hours. The 90th percentile (P90) is 43.6 hours. These are assignment-to-visit times, not total repair times.
2. **Lloyd: challenge the comparison.** In the four weeks starting August 10 the weekly medians ranged from 16.52 to 20.03 hours. In the four weeks starting September 7 they ranged from 37.93 to 44.28. Open work at the weekly cutoffs rose from 22 of 67 requests to 32 of 75. Reopened counts were 8 and 5. Open **Weekly status history**: two of the 11 closures in the week of September 7 lack visit times. What might the chart miss?
3. **Swap roles.** Run `python3 -m throughline review R02`, then `python3 -m throughline review A01`. Check the matching tabs. Only seven and four of eight medians, respectively, can be shown. Hold the eight-week comparison. In R02’s monthly table, July collection is **Unknown** (no rent totals); August survey values are **Withheld** (too few replies). Neither means zero.
4. **Test the denominator.** In April, `M01-U` has 44 occupied homes out of 46 with known status, not 48. `C01` has 7,200 leased square feet out of 8,000 known. `M01-A` measures the commercial portion of the mixed-use building independently. These are additional measurement exercises outside the rental/condominium proposal.

**Fictional recommendation.** Ask the coordinator how access, appointment scheduling and visit logging changed. If unconfirmed appointments explain the delay, the manager could test an earlier reminder. Compare similar weeks for the same property and urgency, including missing times, open work, reopenings and extra staff effort. The generator deliberately lengthens some waits. The exercise establishes neither a real cause nor savings.

## Follow a number back to its source

**Data engineering** here means giving each row a clear meaning, connecting related rows, catching errors and making the report repeatable. All paths below start in `build/throughline/`. Files in `source/` are generated **inputs**; files one level above are **outputs**. Rebuilding replaces the generated files. Keep your work in the code and tests.

| Fictional input | Rows before checks | Meaning of one row |
|---|---:|---|
| `source/scopes.csv` | 6 | One reporting group, its property type and its basis: homes, square feet or common areas. |
| `source/requests.csv` | 1,143 | One request in a scope, with its intake week, work type and urgency. Codes repeat between scopes. |
| `source/events.csv` | 5,816 | One recorded step with a sequence number and local time. Includes cancellations, reassignments, reopenings, missing milestones and repeated export rows. |
| `source/monthly.csv` | 30 | One scope and calendar month, April–September 2026. Rentals have leasing counts, property rent totals in cents and survey totals. Other eligible scopes have occupancy only. |
| `source/durations.csv` | 160 | One count of completed cycles taking a given number of days, for one scope, month and measure. No individual lease or unit records. |

The [generator](../throughline/sample.py) uses fixed starting values for its random choices so both computers get the same records. R01 has 264 homes, R02 has 168 and A01 covers common areas. The 26 maintenance weeks run April 6 through October 4, 2026, Boston time (UTC−04:00 throughout). Each week's **intake** means requests created that week. A closure at or after the next Monday's midnight cannot change that week's result. This is not a count of all older outstanding repairs.

1. [Validation](../throughline/database.py) checks the columns, event order, counts, property totals and [saved file fingerprints](../synthetic/property-controls.json). A fingerprint detects changed file contents. Identical event copies count once; conflicting copies stop the build. The database [schema](../throughline/sql/schema.sql) defines the tables and their links. A request's key is `(scope, request)` within this one fictional firm. An event adds `sequence`.
2. [SQL views](../throughline/sql/metrics.sql) are saved queries. `request_facts` collapses many events to one request at cutoff. `weekly_maintenance` counts statuses, `weekly_intervals` calculates times by stage, and `review_periods` adds four weekly counts at a time. `cycle_medians` uses the number of cycles at each duration. `monthly_metrics` joins those summaries to the monthly totals **after** aggregation, so multiple durations cannot multiply the rent.
3. [Result screening](../throughline/results.py) omits weekly groups below five requests and withholds statistics based on small groups of known observations. It also hides related fields, such as the score total and response count for a withheld survey. Five is an exercise setting, not an approved client rule. The [report](../throughline/report.py) shows routine repairs. The spreadsheet exports separate routine and urgent work where reportable.

| Output | Use it for |
|---|---|
| `index.html` | Open the charts and tables locally. All six fictional scopes are in one analyst file. The selector is not an access control. |
| `weekly.csv`, `intervals.csv`, `periods.csv` | Inspect weekly counts, known and eligible waits by stage, and the two four-week comparisons. Blank cells never imply zero. |
| `monthly.csv` | Review rates with their numerators and denominators. Amounts are in cents; the HTML shows dollars. |
| `metrics.json` | Read the screened results and batch settings from another program. JSON stores named fields and lists. `null` marks a value that is unavailable, withheld or not applicable. |
| `fictional.sqlite` | Inspect the **unscreened fictional** sources, file checks and SQL views. It is a development database, not a client workspace. |
| `inbox/<cutoff>/*.csv` and `manifest.json` | Simulated cumulative source deliveries. `prepare --replace` recreates these pinned inputs. |
| `history/index.html` and `history/<cutoff>/` | Open the delivery timeline and each screened, dated report with its CSV and JSON extracts. The browser selector does not restrict access. |
| `history.sqlite` | Inspect the normalized fictional history, one receipt per source file and the `import_history` summary view. Original input files remain separately in `inbox/`. |
| `automation.sqlite`, `automation.lock` | One local audit row per reporting attempt and a separate file for coordinating writers. The lock file can exist when idle. |

## Practice file ingestion and history

The original `demo` generates one complete dataset directly. The separate ingestion exercise simulates a source system delivering the same fictional history in three **cumulative exports**: each later file contains the records available through a newer cutoff, not just the new rows. Two files use a familiar comma-delimited layout. One uses semicolons, renamed and reordered columns, local date formats and dollars. A mapping converts both layouts to the same fields before calculation.

This teaches **ETL** (extract, transform, load):

1. **Prepare** simulates three source deliveries and their small manifests. The `standard` and `office` files are different presentations of known fictional data. They are stored under `build/throughline/inbox/`.
2. **Extract and transform** reads only the expected files and columns. `throughline/delivery.py` maps headers, dates, status codes and dollar amounts into the project's shared record definitions. Amounts convert to cents without floating-point arithmetic.
3. **Validate and reconcile** checks the manifest, exact cutoffs, row counts, all five approved record sets, timestamps, relationships, duplicates and expected totals. The controls in `synthetic/history-controls.json` pin the invented records. This is deliberately not a generic importer: it rejects arbitrary or client exports.
4. **Load** stores each new request, event, property-month aggregate and duration-frequency row in `history.sqlite`. It records the delivery layout, cutoff, source-file hash, row count and how many records were newly added.
5. **Calculate and report** reconstructs a fresh analytical database for one accepted cutoff, runs the same reviewed SQL, then applies the same screening and report code. A later delivery does not revise an earlier cohort's cutoff.
6. **Verify** repeats those steps, checks database relationships and original delivery hashes, and compares each generated historical report with the saved copy.

### Run the three fictional deliveries

**Normal operation:** Run `python3 -m throughline prepare` once, then `python3 -m throughline automate` whenever you need to process the inbox. The [Automation Center](local-workspace.md#automation-center) starts the same workflow. `automate` never generates or repairs a source file. Success prints the report address. A failed or incomplete attempt returns a nonzero exit code so a calling program can detect the stop.

**To learn each step separately:**

```sh
python3 -m throughline prepare
python3 -m throughline ingest
python3 -m throughline history
python3 -m throughline check-history
open build/throughline/history/index.html
```

`prepare` creates missing inbox folders; `prepare --replace` restores the generated files. `ingest` processes all three cutoffs in order. You can provide one, such as `python3 -m throughline ingest 2026-09-21`, but later cutoffs must wait until earlier ones are accepted. A successful retry says **already loaded; no rows added**. If validation fails, the transaction rolls back and the saved history is unchanged.

The timeline distinguishes **source rows** (what the export contains), **unique rows** (after identical event copies are removed), **already stored**, and **new rows**. It is incorrect to add the cumulative totals together. For example, the September 28 export has 5,578 event rows. Nineteen are identical copies, leaving 5,559 unique events. Of those, 5,320 were stored from the first delivery; this update adds 239 events. Some new events belong to requests that were already stored.

| Cutoff (exclusive, Boston time) | Layout | Requests in export (+ new) | Event rows − copies = unique (+ new) | Property-month rows (+ new) |
|---|---|---:|---:|---:|
| Sep 21, 2026, 00:00 | standard | 1,052 (+1,052) | 5,338 − 18 = 5,320 (+5,320) | 25 (+25) |
| Sep 28, 2026, 00:00 | office | 1,098 (+46) | 5,578 − 19 = 5,559 (+239) | 25 (+0) |
| Oct 5, 2026, 00:00 | standard | 1,143 (+45) | 5,816 − 20 = 5,796 (+237) | 30 (+5) |

The first two exports have April–August monthly totals: September is not a complete calendar month at those cutoffs. The October 5 export adds September for five measured scopes; the condominium association has no monthly occupancy row. Do not mix the separate home and square-foot denominators.

To inspect the receipts directly, paste this at a Python prompt:

```python
from pathlib import Path
from throughline.results import reader

db = reader(Path("build/throughline/history.sqlite"))
query = """
SELECT stop_exclusive, layout, requests, new_requests,
       event_rows, duplicates, events, new_events,
       property_months, new_property_months
FROM import_history ORDER BY stop_exclusive
"""
for row in db.execute(query):
    print(tuple(row))
db.close()
```

In the September 28 row, `5,578 - 19 = 5,559` unique event rows, then `5,559 - 5,320 = 239` newly stored. This query is read-only. `new_property_months = 0` because the September monthly summary is not complete at that cutoff.

### The history design, step by step

| File | Responsibility |
|---|---|
| [`delivery.py`](../throughline/delivery.py) | Simulates the two layouts, reads the manifest, converts values, rejects unexpected files and compares normalized rows with pinned fictional controls. |
| [`database.py`](../throughline/database.py) | Shares parsing and domain checks with the original build; loads only new rows and rechecks chronology, relationships and business totals. |
| [`schema.sql`](../throughline/sql/schema.sql) | Defines the business tables, keys, constraints, source receipts and a view of the latest accepted cutoff. A request, event, property-month summary and duration-frequency row are distinct grains. |
| [`history.sql`](../throughline/sql/history.sql) | Defines a receipt summary: cumulative totals, duplicate copies, prior rows and newly inserted rows. |
| [`history.py`](../throughline/history.py) | Opens one transaction per delivery, rejects skipped cutoffs, checks earlier snapshots, exposes a read-only archive and rebuilds an `as-of` view. |
| [`__main__.py`](../throughline/__main__.py) and [`pipeline.py`](../throughline/pipeline.py) | Handle commands and share the same report build and verification steps between manual and automated runs. |
| [`automation.py`](../throughline/automation.py) and [`automation.sql`](../throughline/sql/automation.sql) | Reserve one run, record its progress and result, check all three reports before refreshing the timeline. |
| [`test_automation.py`](../tests/test_automation.py) | Exercise the command and live admin routes, including interruptions, failures, retries, isolation and report preservation. |
| [`test_history.py`](../tests/test_history.py) | Checks layout mapping, cutoffs, idempotent retry, rollback, preserved earlier reports, read-only review and source verification. |

`ingest` uses a SQLite transaction: the database either accepts the entire checked delivery or none of it. Its supported write path only appends rows. A repeated event in a cumulative export is recognized and not inserted twice. A changed or missing earlier row causes the new cutoff to be rejected rather than silently rewriting history. This does **not** make the local file tamper-proof: a person who edits the database outside the program can alter it. The SHA-256 file fingerprints help detect changes to the saved exercise files; they are not signatures or a security control.

`history.sqlite` holds the event and receipt history. Each dated report in `history/` is rebuilt at its fixed exclusive cutoff. For the request-level maintenance measures, the reporting week is still frozen at the following Monday. For example, October's later load does not rewrite a September week's status at its earlier Monday cutoff. `review --as-of` lets you read the eight-week comparison a manager could have seen at each accepted cutoff:

```sh
python3 -m throughline review R01 --as-of 2026-09-21
python3 -m throughline review R01 --as-of 2026-09-28
python3 -m throughline review R01 --as-of 2026-10-05
```

The September 28 as-of report includes the week of September 21, whose routine first-visit median is **41.54 hours**. The October 5 report adds the September 28 intake week and its **37.93-hour** median. The earlier saved cutoff stays the same. The change in fictional medians is not a real customer result or proof of a cause.

`check-history` is separate from the original `check`: it audits the history database, re-reads the exact source files against their stored receipts, reconstructs all dated reports, and checks for missing, changed or unexpected saved report files. If a check fails, stop and inspect before continuing. Restore the original accepted layout; `python3 -m throughline prepare --replace` recreates the default alternating layouts. Do not edit the fictional controls or data to force a pass.

### What a reporting run guarantees

1. A **lock** gives one process the right to work on this inbox and history. The manual history commands use the same lock. If a worker stops, the operating system releases the lock. The next status check or run marks the abandoned attempt incomplete; its finish time and duration are unknown.
2. Python checks all three deliveries first, then calls `history.ingest` in date order. Each accepted delivery commits separately. If a later step fails, accepted rows stay in the archive. A retry checks their receipts and skips inserting them again. The dashboard's date selector lists accepted data; the Automation Center separately identifies the last successful reporting run.
3. **Staging** means building the reports in a temporary folder. Verification checks receipts, recreates the output and compares the three R01 first-visit medians and known counts with [worked answers](../synthetic/expected-results.md#fictional-import-and-history-checks). It adds complete dated folders and replaces the timeline last. A stopped refresh can leave a new unlinked folder for the next run to check and reuse. An existing dated report that differs stops the refresh for inspection.
4. `python3 -m throughline automate --status` lists the latest 50 attempts. The full local log records the initiating practice username or Terminal, UTC times, step, cutoff when known, number of deliveries added and a short result. The application blocks edits and deletions of finished attempts. Keep this generated database with the local exercise; discard it with the exercise when it is no longer needed. It is not a tamper-proof log.

### Practice a failure and retry

**Fictional drill for each Mac.** In a new Terminal window, from the project folder, set a temporary data root for this exercise. Run one line at a time. Check that `echo` prints a new temporary folder before continuing.

```sh
export THROUGHLINE_DATA="$(mktemp -d)"
echo "$THROUGHLINE_DATA"
python3 -m throughline prepare
python3 -m throughline automate
python3 -m throughline prepare --layout office --replace
python3 -m throughline automate
python3 -m throughline automate --status
```

Expect **#1 SUCCESS** with three new deliveries, then **#2 FAILED** at **Update history**. The office layout is valid, but the accepted September 21 file was originally in the standard layout. The receipt identifies that change. Run `open "$THROUGHLINE_DATA/history/index.html"` on a Mac and check that the earlier timeline still works. Restore the original layouts:

```sh
python3 -m throughline prepare --replace
python3 -m throughline automate
python3 -m throughline check-history
python3 -m throughline automate --status
```

Expect **#3 SUCCESS**, zero new deliveries and still 5,796 distinct events. Close this Terminal window to return to the usual settings. For a portable version including the browser API, run `python3 -m unittest discover -s tests -p 'test_automation.py' -v` (Windows: use `py -3` and double quotes). The tests create and clean up their own folders.

### Try a SQL query

After `check` passes, type `python3` in Terminal. At the Python prompt paste this block:

```python
from pathlib import Path
from throughline.results import reader
db = reader(Path("build/throughline/fictional.sqlite"))
query = """
SELECT request, (visited - assigned) / 60 AS wait_minutes
FROM request_facts
WHERE scope = ? AND week = ? AND urgency = 'routine'
  AND status = 'closed' AND assigned IS NOT NULL AND visited IS NOT NULL
ORDER BY wait_minutes
"""
print([tuple(row) for row in db.execute(query, ("R01", "2026-09-28"))])
db.close()
exit()
```

`SELECT` chooses the columns, `WHERE` keeps matching requests and `ORDER BY` sorts the waits. The two `?` placeholders take the scope and week separately from the SQL. The stored times are seconds; divide the difference by 60 for minutes. `IS NOT NULL` requires an actual timestamp, so a zero-minute wait still qualifies.

The sixth of 11 rows is `W0506`, **2,276 minutes**. In `source/events.csv` find R01’s first assignment at September 30, 18:15, the reassignment at 18:30 and the October 2 visit at 08:11. From the first assignment it is 37 hours 56 minutes, or **37.93 decimal hours**. Starting at the second assignment loses 15 minutes. Check the [worked examples](../synthetic/expected-results.md#fictional-backend-checks) for another calculation.

## Verify, recover and decide what to do next

```sh
python3 -m unittest discover -s tests -v
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
python3 -m throughline check-history
```

The [backend tests](../tests/test_backend.py) and [history tests](../tests/test_history.py) check known results, malformed inputs, missing values, a stable no-change example, alternate file layouts, idempotent retries, cutoff order, rollback, preserved history and recovery. The separate December exercise checks the 10-hour rental and 19-hour condominium completion medians. `check` alone establishes repeatability; a wrong formula can repeat perfectly.

- **If a check fails:** Stop using the affected result. Close any spreadsheet or database holding the file open. Verify the project version and Python/SQLite versions, rerun `demo` then `check`, and refresh the browser. A build error can leave an earlier report on disk. If the error persists, compare the source code and controls with the saved revision. Do not change expected totals to make a test pass.
- **At the next working session:** Each founder runs the same revision on their own Mac, explains one number and identifies one gap. Compare the results and record review time. As a coding exercise, change the read-only query to inspect R01 on `2026-09-07`: only nine of 11 waits are known. Explain why the two missing times do not erase the closures.
- **For the history exercise:** Both founders run `prepare`, `ingest`, `history` and `check-history`. Richard explains the difference between 5,578 source event rows and 239 new events in the second delivery. Lloyd compares `review R01 --as-of 2026-09-28` and `--as-of 2026-10-05`; then swap roles. Confirm the first report is unchanged after the final load.
- **For discovery:** Use the [interview guide](../discovery/interview-guide.md) to learn about a recent decision before suggesting a reminder. Ask what the recorded times mean and who could authorize a restricted export. Keep original notes outside this project. A real pilot needs [separate scope, permissions and review](../business/mvp-skeleton.md#proposed-pilot-workflow). Never substitute client files into this exercise.
