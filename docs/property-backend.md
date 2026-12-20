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
2. **Lloyd: challenge the comparison.** In the four weeks starting August 10 the weekly medians ranged from 16.52 to 20.02 hours. In the next four they ranged from 37.93 to 44.27. Open work at the weekly cutoffs rose from 22 of 67 requests to 32 of 75. Reopened counts were 8 and 5. Open **Weekly status history**: two of the 11 closures in the week of September 7 lack visit times. What might the chart miss?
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
```

The [backend tests](../tests/test_backend.py) check known results, malformed inputs, missing values, a stable no-change example and recovery. The separate December exercise checks the 10-hour rental and 19-hour condominium completion medians. `check` alone establishes repeatability; a wrong formula can repeat perfectly.

- **If a check fails:** Stop using the affected result. Close any spreadsheet or database holding the file open. Verify the project version and Python/SQLite versions, rerun `demo` then `check`, and refresh the browser. A build error can leave an earlier report on disk. If the error persists, compare the source code and controls with the saved revision. Do not change expected totals to make a test pass.
- **At the next working session:** Each founder runs the same revision on their own Mac, explains one number and identifies one gap. Compare the results and record review time. As a coding exercise, change the read-only query to inspect R01 on `2026-09-07`: only nine of 11 waits are known. Explain why the two missing times do not erase the closures.
- **For discovery:** Use the [interview guide](../discovery/interview-guide.md) to learn about a recent decision before suggesting a reminder. Ask what the recorded times mean and who could authorize a restricted export. Keep original notes outside this project. A real pilot needs [separate scope, permissions and review](../business/mvp-skeleton.md#proposed-pilot-workflow). Never substitute client files into this exercise.
