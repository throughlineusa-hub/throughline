# Running ThroughLine on different machines

Use this guide to move a **specific version of the project** between computers. An environment is the hardware, operating system, installed tools and settings that run the code. Portability means a colleague can reproduce a result in another environment. The test is whether the same fictional records give the same answers.

Start with the [feature guide](../business/mvp-skeleton.md). The repository contains an [offline reporting backend](property-backend.md), a [local practice workspace, Automation Center](local-workspace.md#automation-center) and [Alert Center](local-workspace.md#alert-center), a one-week maintenance example, tests, documents, a documentation checker and a PDF builder. The proposed service uses each client's approved channels, such as existing portals for property owners and boards. There is no live client service, data API connector, cloud integration, AI integration or subscriber application to install.

## Offline readiness and board view

Open [Ask ThroughLine](prototypes/ask-throughline.html) directly in a current browser. Follow the [print checks](prototypes/ask-throughline-guide.md#print-and-verify). No server, network or file upload is needed. `python3 -m unittest tests.test_ask_throughline` runs the live **Demo checks** in local Chromium or Chrome when found on PATH as `chromium` or `google-chrome`, or at the standard Mac Chrome location. Otherwise the browser test reports a skip; open **Demo checks** manually. No download is attempted.

## Tier 1 screening and risk scoring

Use the same Python environment as the workspace. No additional packages or network access are needed. Run `python3 -m unittest tests.test_policies tests.test_cross_phase -v` (Windows: `py -3` instead of `python3`). The tests use disposable fictional exports. A prohibited column must stop the run before reporting, with a sanitized control ID. See [handling a restricted delivery](local-workspace.md#runs-intake-validation-and-the-whole-pipeline).

**Fictional hand check:** In Python, compare the fourth observation with just the first three:

```python
from throughline.policies import FICTIONAL_BANDS, score_risk

print(score_risk([9, 10, 11, 8], adverse="down", bands=FICTIONAL_BANDS))
```

Expect mean 10, sample σ 1, signed z −2 and Red (lower is worse). The baseline is provisional: three prior periods. Remove `bands` and the band becomes `Not established`. The scorer expects an ordered window for one verified measure and scope. Include gaps as `None`; never drop them. Use `throughline.services.margin_risk(folder, cutoff)` inside the local exercise to rebuild a recorded gross-margin check before scoring. It returns the evidence fingerprint, periods and rule version without editing the check.

## Phase 5 TCLE, Centralized Config & Stage 0–7 MVP Acceptance Checks

Run the full fictional Stage 0–7 acceptance test (proving two fictional consulting organizations `ORG-3` and `ORG-4` with different mappings and guardrails, AI/MCP disabled, CSRF guards, `CP-RET-001`, and multi-org + `learning_center/` backup/restore) plus all 14 TCLE scenarios and Stage A/B offline/local MCP checks:

```sh
python3 -m unittest tests.test_tcle_scenarios tests.test_mvp_stage0_to_7 tests.test_learning_engine tests.test_mcp_sandbox tests.test_mcp_local -v
python3 -m throughline learn demo
python3 -m throughline mcp-sandbox
python3 -m throughline mcp-local check
```

To evaluate Stage B local Ollama drafting on a Mac with `ollama serve` running and `qwen3:4b-instruct` pulled, run either `python3 -m throughline mcp-local eval-ollama --model qwen3:4b-instruct` (CLI) or `THROUGHLINE_LOCAL_OLLAMA_MODEL=qwen3:4b-instruct python3 -m throughline serve` and open **Learning Center → Engagement → Local Ollama Briefing Draft** (loopback `127.0.0.1` only, zero cloud egress, unapproved drafts verified against Tier 1 evidence). All essential platform workflows run 100% manually when `THROUGHLINE_LOCAL_OLLAMA_MODEL` is unset or Ollama is stopped.

## Working together on two Macs

Richard and Lloyd both code and consult. Each Mac can run the fictional calculations independently. Neither has to act as the other’s server.

1. Use individual GitHub accounts and set up OpenCode separately on each Mac. Share a reviewed version through an authorized private GitHub repository when available, or use the ZIP procedure below. Signing up for GitHub does not publish a local commit.
2. Take separate working copies. For parallel changes, create a branch (a separate line of work) for each task. Have the other founder review the changes and repeat the checks against the same commit ID.
3. Share code, Markdown, publication PDFs and fictional tests. Do not synchronize client records, original interview notes, report drafts, access keys or local model files through the repository. Live work would need a separately approved environment.
4. Regenerate the fictional data and reports on each Mac. Compare the numbers for each portfolio. Record the Mac chip, memory, system version, Python and SQLite versions and results. A passing check on one Mac does not verify the other.

**Coding and client analysis are separate.** [OpenCode's project settings](../opencode.jsonc) select a hosted development model. The founder permits it to receive project code, documents and fictional data only ([decision](../business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials)). Never send client records, interviews or private analyses. Client analysis follows the [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model), where local AI may assist internal work. Running the Python example does not contact the coding assistant.

## Choose the task

| Task | macOS | Windows | Linux |
|---|---|---|---|
| Read reports or edit sources | PDF reader, UTF-8 text editor | Same | Same |
| Run the maintenance example and documentation checks | Python 3.9+ | Python 3.9+ | Python 3.9+ |
| Run the fictional backend and reporting commands | Python 3.9+ with SQLite 3.28+, writable project folder and browser for previews | Same | Same |
| Sign in to the workspace or run the full test suite | Same, plus `hashlib.scrypt` in that Python build | Same | Same |
| Copy a saved version | Git or extract a ZIP | Same | Same |
| Rebuild or compare the published PDFs | Mac with Apple command-line tools and fonts | Use the checked-in PDFs; send source changes to a Mac | Same as Windows |

The Python scripts use only the standard library, the modules included with Python. The backend uses Python's `sqlite3` module to create a local database file. It needs no separate database server, package installation, API key or internet access. Choose a Python installer matching the destination processor (x86-64 or ARM64) and OS. Do not transfer a compiled program or an installed Python environment from the other machine.

**Check sign-in support:** Run `python3 -c "import hashlib; print(hasattr(hashlib, 'scrypt'))"` (Windows: substitute `py -3`). Expect `True`. Some system Python builds omit this password function. If you see `False`, use a current Python distribution that includes it and run the same check again before starting the workspace.

**Verification record:** At the history milestone on December 20, 2026, one ARM64 Mac running macOS 26.2 passed all 15 backend and history tests with Python 3.9.6 (SQLite 3.51.0), 3.12.7 and 3.13.1 (both SQLite 3.45.3). Phase 1 browser checks used Python 3.12.7 on that Mac: all seven practice accounts, a changed export, a preserved timeline and a successful retry. The system Python 3.9.6 ran `prepare`, `automate` and `automate --status` but lacks `scrypt` for sign-in. Phase 2 checks on December 21, 2026 used the same Mac: Python 3.12.7 ran the full test suite, auto-tests and browser checks of the Alert Center; the system Python 3.9.6 ran `automate`, `monitor` and the monitoring detection tests. Phase 2.5 checks on December 21, 2026 used the same Mac and Python 3.12.7: the full test suite, auto-test, `python3 -m throughline.validation`, `python3 -m throughline.recovery`, `python3 -m throughline.benchmark` and browser checks of Verify this finding. Phase 4.5 checks on December 21, 2026 used the same Mac and Python 3.12.7: the full test suite, auto-test, both fictional services clients and browser checks of the engagement screens. PDF checks used Apple Swift 5.8.1. Windows, Linux and the second Mac have not been verified directly. These results cover the bundled exercise, not a model or a live connection.

## 1. Get the same version

Use a trusted project copy. In Terminal or PowerShell, open the folder containing `README.md`, `business`, `scripts`, `synthetic`, `throughline` and `tests`. If it is a Git checkout, run:

```sh
git status --short
git rev-parse HEAD
```

The first command lists local changes; no output means the checkout is clean. The second prints the **commit ID**, the identifier of the saved version. Record it. A change saved only on the first computer is not automatically available on another.

**Option A — transfer a ZIP, including when there is no shared repository.** On the source computer with Git, run the following from the project folder. It creates `ThroughLine.zip` one folder above it. Choose a new name if that file exists.

```sh
git archive --format=zip --prefix=ThroughLine/ --output=../ThroughLine.zip HEAD
```

Send the archive and commit ID via an approved channel. It contains the committed project, including PDFs and fictional records, without local edits or Git history. Extract the entire archive on the destination; running from a ZIP viewer or copying only `scripts` will break relative paths. The extracted folder is not a Git checkout. Keep the sender's commit ID with the handoff.

**Option B — clone an accessible repository.** If the revision exists in an authorized shared repository or a mounted Git folder, install [Git](https://git-scm.com/downloads). From a parent directory, replace both quoted placeholders below with the actual location and ID:

```sh
git clone "REPOSITORY-URL-OR-PATH" ThroughLine
cd ThroughLine
git switch --detach "COMMIT-ID"
git rev-parse HEAD
```

Confirm the ID matches. The detached checkout pins the review to that version. To make edits in that checkout, create a branch first with `git switch -c pilot-review`. If Git cannot find the revision, obtain the saved version from the source machine. A ZIP is sufficient for the checks.

Transfer only project files. Keep credentials, client exports, interviews, lookup tables and local settings containing secrets out of the project and the handoff.

## 2. Run the portable checks

Use the commands for your system. Substitute the actual path to the extracted or cloned folder. Quotation marks keep spaces in a path together. If you are already in the project folder, skip the first command.

### macOS or Linux

On a Mac, install a current [Python 3 release](https://www.python.org/downloads/macos/) if needed. On Linux, install Python 3 with the distribution's software manager. On Debian or Ubuntu the package is `python3`. Run in Terminal:

```sh
cd "$HOME/Documents/ThroughLine"
python3 --version
python3 -c "import platform, sqlite3; print(platform.platform(), sqlite3.sqlite_version)"
python3 -m throughline demo
python3 -m throughline check
python3 -m throughline review R01
python3 -m throughline prepare --replace
python3 -m throughline ingest
python3 -m throughline history
python3 -m throughline review R01 --as-of 2026-09-28
python3 -m throughline check-history
python3 -m throughline automate
python3 -m throughline automate --status
python3 -m throughline intake prepare
python3 -m throughline run
python3 -m unittest discover -s tests -v
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
python3 -m throughline autotest
```

### Windows

Install [Python for Windows](https://www.python.org/downloads/windows/) with the Python launcher available, then open a new PowerShell window:

```powershell
Set-Location "$HOME\Documents\ThroughLine"
py -3 --version
py -3 -c "import platform, sqlite3; print(platform.platform(), sqlite3.sqlite_version)"
py -3 -m throughline demo
py -3 -m throughline check
py -3 -m throughline review R01
py -3 -m throughline prepare --replace
py -3 -m throughline ingest
py -3 -m throughline history
py -3 -m throughline review R01 --as-of 2026-09-28
py -3 -m throughline check-history
py -3 -m throughline automate
py -3 -m throughline automate --status
py -3 -m throughline intake prepare
py -3 -m throughline run
py -3 -m unittest discover -s tests -v
py -3 scripts\pilot_example.py
py -3 scripts\check_docs.py
py -3 -m throughline autotest
```

If `py` is unavailable but `python --version` reports a suitable Python 3 installation, replace `py -3` with `python`. Select a supported Python release for a new installation.

### What success looks like

Run the commands separately. Stop on an error. The `demo` output, generated fictional inbox, history database and dated reports are under `build/throughline/`, which is excluded from Git and must be regenerated after a transfer. The base exercise uses `fictional.sqlite`; the separate history exercise uses `history.sqlite`. Open the base `index.html` or `history/index.html` in a browser. Use the [backend walkthrough](property-backend.md) for a guided review and SQL practice.

1. **Backend:** Expect 1,143 requests, 5,796 unique events and 30 property-month summaries. `check` reports a match with a fresh run. `review R01` prints eight weeks, latest first. Verify **37.93 hours** for the latest median wait from assignment to first visit. The [test suite](../tests/test_backend.py) finishes with `OK`.
2. **History exercise:** `ingest` lists three cutoffs: **1,052 requests** with **5,320 events**; **1,098** with **5,559**; then **1,143** with **5,796**. The second delivery adds **46 requests and 239 events**, not the cumulative totals again. `check-history` reports that receipts and dated reports match.
3. [The one-week example](../scripts/pilot_example.py) reads only the bundled [fictional event log](../synthetic/work-orders.csv) and [expected results](../synthetic/expected-results.md). Expect five rental requests and three condominium requests. Median completion times are **10 hours** and **19 hours**, respectively. The last line is `OK: both portfolios match the hand calculations.` Compare both groups, not a combined average.
4. [The documentation check](../scripts/check_docs.py) prints `OK:` with Markdown and link counts. It checks navigation, business rules, public fee restrictions, fictional figures, KPI and ROI controls and ten publication paths. Verify rendered pages on a Mac.

5. **Reporting automation:** After the manual history steps, `automate` prints three passing backtests, verifies all three reports and adds **zero** deliveries. `automate --status` shows the latest attempt. Each computer creates its own `automation.sqlite` and lock file under `THROUGHLINE_DATA` (default `build/throughline/`). Compare results, not run numbers or elapsed seconds. Try the [recovery drill](property-backend.md#practice-a-failure-and-retry).
6. **Interactive workspace and auto-tests:** `autotest` ends with `PASS: 37 passed, 0 failed, 0 skipped` and names its report under `build/throughline/issues/`. To use the workspace, run `python3 -m throughline serve` (Windows: `py -3 -m throughline serve`) and open `http://127.0.0.1:8765`. The first `serve` creates practice accounts and writes their temporary passwords to `build/throughline/practice-logins.md`; the accounts database is created separately on each computer and is never copied between them. Settings come from `THROUGHLINE_*` session variables; in PowerShell set one with `$env:THROUGHLINE_PORT = "8800"`. The [workspace guide](local-workspace.md) covers roles and limits. If the port is busy, choose another. To keep the server running, use `python3 -m throughline keepalive install` on a Mac; on Windows or Linux run `python3 -m throughline keepalive run` (Windows: `py -3 -m throughline keepalive run`) in a window that stays open. The login agent and its records belong to each computer and are never copied.
7. **Intake and runs:** After the history steps, `intake prepare` places three messy practice deliveries in `build/throughline/intake/incoming/`, and `run` reports each as already accepted with nothing loaded. The tests take the same exports through a fresh fictional firm and expect the six worked alerts. `python3 -m throughline release` installs new code only after the tests, documentation checks and three backtests pass; Windows uses `py -3 -m throughline release`. The release folder and the intake folder belong to each computer and are never copied.

If these checks pass on both computers, record the commit ID, operating system, processor, Python and SQLite versions and results together. They cannot establish that production access controls or client delivery work.

## 3. Publish or verify PDFs on a Mac

The PDF builder uses Apple's AppKit and PDFKit. Installing Swift alone on Windows or Linux, including a Linux container, does not provide those frameworks. Use a Mac for this step. Anyone can open the saved PDFs from the [document index](../README.md#what-to-share).

1. On the Mac, run `xcode-select --install` if the Xcode Command Line Tools are missing. Finish installation. In Font Book, check that Helvetica, Helvetica Bold and Georgia are enabled.
2. In the project folder, confirm the toolchain and compare the current files without overwriting them:

```sh
sw_vers
uname -m
xcode-select -p
swiftc --version
sh scripts/pdf.sh --check
```

Expect ten `OK` lines. The script compiles from source in a temporary directory and removes the executable when done. A writable temporary directory is required. The comparison checks text, page counts, matching renders and link destinations. A different OS or font version may change layout even with identical source.

3. After editing a stakeholder document, rebuild and verify it. For the infographic:

```sh
sh scripts/pdf.sh review
sh scripts/pdf.sh --check review
```

For all documents run `sh scripts/pdf.sh` then `sh scripts/pdf.sh --check`. Review the pages visually and check the email link. See [all PDF commands and output names](../scripts/pdf/README.md). Send the updated sources and verified PDFs together. If PDF work happens on another computer, review the returned revision before sharing it.

## 4. Optional local AI evaluation on the Macs

**Proposed experiment, separate from the project scripts.** Local inference means running a downloaded model on the computer to produce a response. The first Mac has an Apple M1 and 8 GB of memory. Check the other Mac under **Apple menu → About This Mac**. [Ollama](https://ollama.com/download/mac) and [Qwen3 4B](https://ollama.com/library/qwen3:4b) are candidates for a fictional test. The model download is about 2.5 GB; running it needs additional memory. Neither the model nor its performance on either Mac has been validated for ThroughLine.

1. Check the [Mac requirements](https://docs.ollama.com/macos) and model license. Ollama currently requires macOS 14 or newer. Install the same tool version on each Mac. Quit any already running Ollama app or server first so the test uses the settings below.
2. In Terminal, start a local-only server. `127.0.0.1` means this computer. `OLLAMA_NO_CLOUD=1` disables Ollama cloud features for this process. Check startup output for `Ollama cloud disabled: true` as described in the [local FAQ](https://docs.ollama.com/faq). Stop if the setting is not confirmed.

```sh
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 ollama serve
```

3. In a second Terminal window, use the local server. The initial model download requires internet access. Compare `ollama --version` and the model ID in `ollama list` on both computers; the name alone can refer to a newer build.

```sh
export OLLAMA_HOST=127.0.0.1:11434
ollama --version
ollama pull qwen3:4b
ollama list
```

4. Disconnect from the network after downloading. Keep the first window open. In the second, give the model a short **fictional** summary, never a work-order file.

```sh
ollama run qwen3:4b "Fictional rental repairs. Missing visit times: week 1, 2 of 10 closed (20%); week 2, 3 of 20 (15%). Describe the change in one sentence. Do not infer a cause."
```

5. Check the answer: the count rose by one and the share fell by five percentage points. Reject a claim that a visit never happened. Record elapsed time, memory use and corrections. Stop the model with `ollama stop qwen3:4b` and stop the server with Control-C in its window. Rerun the ordinary Python example; all figures must still match.

An offline response alone does not verify isolation. Before any use beyond this experiment, restrict external connections at the system level, check network activity with the computer online, review local logs and temporary storage, and test a stopped model. The [acceptance criteria](../business/mvp-skeleton.md#acceptance-and-review) require manual completion of internal work without cloud fallback. Confirm each machine independently.

## 5. External services and source retrieval are separate tests

Two outside connections need separate tests. An **external cloud API** receives only cleared material for approved public tasks. A **source retrieval** connection lets an authorized importer read coded maintenance events and specifically approved aggregate property measures. Rent collection input is limited to reconciled property-level rent-due and rent-collected totals. The model must have no access to either connection, its credentials or raw responses. There is no command in this project to call an external service or fetch client data.

To test a future importer, simulate the [fictional event log](../synthetic/work-orders.csv) in multiple pages and compare the result with the file using the same cutoff. Test separate property-level occupancy, lease, collection and satisfaction aggregates with known answers; reject unit-level financial data and individual survey responses. Remove a page, repeat a page and simulate an expired permission. Hold incomplete imports and do not inflate totals on retry. Inspect each simulated cloud request; block internal figures, prompts, findings and drafts. See the [future client import and AI checks](../synthetic/expected-results.md#future-client-import-and-local-ai-checks) and [property KPI formula checks](../synthetic/expected-results.md#property-kpi-formula-checks-fictional).

## Troubleshooting

| Symptom | What to check |
|---|---|
| `python3`, `py` or `git` not found | Install the right tool for that machine and reopen the terminal. A ZIP recipient does not need Git. |
| File not found or broken link | Check the folder, filename capitalization, complete extraction and version. Linux commonly distinguishes upper and lower case. |
| `No module named throughline` or `sqlite3` missing or too old | Start in the project folder. Check the Python installation includes `sqlite3` and reports SQLite 3.28 or newer. The SQL uses window functions to rank records within groups. |
| Backend output missing, changed or locked | Close any database or spreadsheet editor. Run `demo` then `check` from the same revision. Refresh the browser. The [walkthrough](property-backend.md#verify-recover-and-decide-what-to-do-next) explains how to diagnose a persistent error. |
| Wrong counts, time error or conflicting duplicate | Compare the source columns and original time offsets with a clean copy. Spreadsheet software can rewrite codes and dates. Do not adjust the expected results to force a pass. |
| Public fees or inaccurate claims | Compare with the [commercial rule](../business-development-rule.md), correct the source and rebuild. |
| Script reports a carriage return or a page break is missed | Save text as UTF-8 with LF line endings. The [Git attributes](../.gitattributes) set those endings for the project sources. |
| Missing Apple frameworks, compiler or font | Confirm you are on a Mac, check the selected developer tools and enable the fonts. A Windows or Linux Swift installation is insufficient. |
| PDF marked out of date | Check the source revision and Mac environment first. Review any changed layout, then rebuild and check again on the publishing Mac. |

## Moving between stages of work

Development uses fictional records. Quality review repeats the known answers independently. A proposed client preview would also use fictional records to confirm measures, recipients and permissions. Production would need separately approved access, storage, retention, recovery and release checks. There is no live deployment command in this project. See [environment responsibilities](../business/technical-background.md#3-system-construction-environments) and [pilot acceptance criteria](../business/mvp-skeleton.md#acceptance-and-review).
