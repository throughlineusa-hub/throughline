# Running ThroughLine on different machines

Use this guide to move a **specific version of the project** between computers. An environment is the hardware, operating system, installed tools and settings that run the code. Portability means a colleague can reproduce a result in another environment. The test is whether the same fictional records give the same answers.

Start with the [feature guide](../business/mvp-skeleton.md). The repository contains documents, an offline maintenance example, a documentation checker and a PDF builder. The proposed service uses each client's approved channels, such as existing portals for property owners and boards. There is no live dashboard, client database, data API connector, cloud integration, AI integration or subscriber application to install.

## Working together on two Macs

Richard and Lloyd both code and consult. Each Mac can run the fictional calculations independently. Neither has to act as the other’s server.

1. Use individual GitHub accounts and set up OpenCode separately on each Mac. Share a reviewed version through an authorized private GitHub repository when available, or use the ZIP procedure below. Signing up for GitHub does not publish a local commit.
2. Take separate working copies. For parallel changes, create a branch (a separate line of work) for each task. Have the other founder review the changes and repeat the checks against the same commit ID.
3. Share code, Markdown, publication PDFs and fictional tests. Do not synchronize client records, original interview notes, report drafts, access keys or local model files through the repository. Live work would need a separately approved environment.
4. Compare the numbers for each portfolio. Record the Mac chip, memory, system version, Python version and results. A passing check on one Mac does not verify the other.

**Coding and client analysis are separate.** [OpenCode's project settings](../opencode.jsonc) select a hosted development model. The founder permits it to receive project code, documents and fictional data only ([decision](../business/decision-log.md#2026-12-20--hosted-coding-assistant-for-project-materials)). Never send client records, interviews or private analyses. Client analysis follows the [hybrid model](../business/decision-log.md#2026-12-20--hybrid-model), where local AI may assist internal work. Running the Python example does not contact the coding assistant.

## Choose the task

| Task | macOS | Windows | Linux |
|---|---|---|---|
| Read reports or edit sources | PDF reader, UTF-8 text editor | Same | Same |
| Run the maintenance example and documentation checks | Python 3.9+ | Python 3.9+ | Python 3.9+ |
| Copy a saved version | Git or extract a ZIP | Same | Same |
| Rebuild or compare the published PDFs | Mac with Apple command-line tools and fonts | Use the checked-in PDFs; send source changes to a Mac | Same as Windows |

The Python scripts use only the standard library, the modules included with Python. No package installation, virtual environment, database, API key, special graphics hardware or internet access is needed once the files and tools are present. Choose a Python installer matching the destination processor (x86-64 or ARM64) and OS. Do not transfer a compiled program or an installed Python environment from the other machine.

**Verification record:** On December 20, 2026, the project checks used macOS 26.2, native ARM64 Python 3.12.7 and Apple Swift 5.8.1. The previous revision also passed with native Python 3.13.1 and x86-64 Python 3.9.6 through Rosetta (Apple's Intel translation layer) on that Mac. Windows, Linux and the second Mac have not been verified directly. These results cover the bundled scripts, not a model or a live connection.

## 1. Get the same version

Use a trusted project copy. In Terminal or PowerShell, open the folder containing `README.md`, `business`, `scripts` and `synthetic`. If it is a Git checkout, run:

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
python3 -c "import platform; print(platform.system(), platform.release(), platform.machine())"
python3 scripts/pilot_example.py
python3 scripts/check_docs.py
```

### Windows

Install [Python for Windows](https://www.python.org/downloads/windows/) with the Python launcher available, then open a new PowerShell window:

```powershell
Set-Location "$HOME\Documents\ThroughLine"
py -3 --version
py -3 -c "import platform; print(platform.system(), platform.release(), platform.machine())"
py -3 scripts\pilot_example.py
py -3 scripts\check_docs.py
```

If `py` is unavailable but `python --version` reports a suitable Python 3 installation, replace `py -3` with `python`. Select a supported Python release for a new installation.

### What success looks like

Both commands print results to the terminal, write no reports and exit with code 0 on success. A failure prints an error and exits with a nonzero code. Run them separately and check both results.

1. [The example](../scripts/pilot_example.py) takes no arguments. It reads only the bundled [fictional event log](../synthetic/work-orders.csv) and [expected results](../synthetic/expected-results.md). Expect five rental requests and three condominium requests. Median completion times are **10 hours** and **19 hours**, respectively. The last line is `OK: both portfolios match the hand calculations.` Compare both groups, not a combined average.
2. [The documentation check](../scripts/check_docs.py) also takes no arguments. Expect `OK:` followed by Markdown and local link counts. It checks local links, headings, navigation, working rules, selected scope wording, status and contact details. It checks the single Executive Summary against the pilot terms and the [return on investment formula](../business/kpi-register.md#evaluating-the-return-on-a-change), and checks the four publication paths and configured page counts. Use the Mac checks below for the actual PDF pages. External websites and the meaning of each claim still need separate review.

If these checks pass on both computers, record the commit ID, operating system, processor, Python version and results together. The two commands test the local calculation and document set only. They cannot establish that production access controls or client delivery work.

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

Expect four `OK` lines. The script compiles from source in a temporary directory and removes the executable when done. A writable temporary directory is required. The comparison checks text, page counts, matching renders and link destinations. A different OS or font version may change layout even with identical source.

3. After editing a stakeholder document, rebuild its PDF and verify it. For the consolidated property management Executive Summary:

```sh
sh scripts/pdf.sh property
sh scripts/pdf.sh --check property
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

To test a future importer, simulate the [fictional event log](../synthetic/work-orders.csv) in multiple pages and compare the result with the file using the same cutoff. Test separate property-level occupancy, lease, collection and satisfaction aggregates with known answers; reject unit-level financial data and individual survey responses. Remove a page, repeat a page and simulate an expired permission. Hold incomplete imports and do not inflate totals on retry. Inspect each simulated cloud request; block internal figures, prompts, findings and drafts. See the [worked checks](../synthetic/expected-results.md#future-import-and-local-ai-checks) and [property KPI formula checks](../synthetic/expected-results.md#property-kpi-formula-checks-fictional).

## Troubleshooting

| Symptom | What to check |
|---|---|
| `python3`, `py` or `git` not found | Install the right tool for that machine and reopen the terminal. A ZIP recipient does not need Git. |
| File not found or broken link | Check the folder, filename capitalization, complete extraction and version. Linux commonly distinguishes upper and lower case. |
| Wrong counts, time error or conflicting duplicate | Compare the six CSV columns and original time offsets with a clean copy. Spreadsheet software can rewrite codes and dates. Do not adjust the expected results to force a pass. |
| Pilot terms disagree | Compare the consolidated Executive Summary with [pricing](../business/pricing.md#property-management-pilot). Resolve the source first; rebuild the affected PDF on a Mac. |
| Script reports a carriage return or a page break is missed | Save text as UTF-8 with LF line endings. The [Git attributes](../.gitattributes) set those endings for the project sources. |
| Missing Apple frameworks, compiler or font | Confirm you are on a Mac, check the selected developer tools and enable the fonts. A Windows or Linux Swift installation is insufficient. |
| PDF marked out of date | Check the source revision and Mac environment first. Review any changed layout, then rebuild and check again on the publishing Mac. |

## Moving between stages of work

Development uses fictional records. Quality review repeats the known answers independently. A proposed client preview would also use fictional records to confirm measures, recipients and permissions. Production would need separately approved access, storage, retention, recovery and release checks. There is no live deployment command in this project. See [environment responsibilities](../business/technical-background.md#3-system-construction-environments) and [pilot acceptance criteria](../business/mvp-skeleton.md#acceptance-and-review).
