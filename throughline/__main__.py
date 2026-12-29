"""Run from the project root: python3 -m throughline demo"""

import argparse
import csv
import sqlite3
import sys
import threading
from contextlib import closing

from . import alerts, automation, config, database, delivery, history, results
from .pipeline import DB, check, demo, historical_reports


def review(db, scope):
    query = (database.SQL / "review.sql").read_text(encoding="utf-8")
    rows = db.execute(query, {"scope": scope})
    day = db.execute("SELECT stop_exclusive FROM batch").fetchone()[0][:10]
    print(f"Fictional {scope} · before {day} · routine requests · assignment to visit (hours), closed only")
    print(" | ".join(field[0] for field in rows.description))
    for row in rows:
        print(" | ".join(str(v) if v is not None else "—" for v in row))
    print("— = unknown or withheld. Open is weekly intake only. Reopened overlaps other statuses.")


def seed_accounts(settings, quiet=False):
    """Load the fictional organizations once and save their temporary passwords on this computer only."""
    import json
    from . import accounts
    store = accounts.Store(settings.accounts)
    if not store.empty():
        if not quiet:
            print("Accounts already exist; nothing seeded. Use: python3 -m throughline accounts reset USERNAME")
        return None
    note = settings.accounts.with_name("practice-logins.md")
    if note.exists() or note.is_symlink():
        raise ValueError("an earlier practice login file exists; secure it separately before seeding accounts")
    logins = store.seed(json.loads(settings.directory.read_text(encoding="utf-8")), config.DATA_FOLDERS)
    _write_logins(note, logins)
    print(f"Seeded {len(logins)} fictional practice accounts. Temporary passwords: {note}")
    return note


def _write_logins(note, logins):
    lines = ["# Fictional practice logins (this computer only; never commit or share)", "",
             "Each password is temporary: you must choose a new one at first sign-in.", "",
             "| Organization | Username | Role | Temporary password |", "|---|---|---|---|"]
    lines += [f"| {org} | {user} | {role} | `{password}` |" for org, user, role, password in logins]
    with note.open("x", encoding="utf-8") as stream:
        note.chmod(0o600)
        stream.write("\n".join(lines) + "\n")


def add_missing_accounts(settings):
    """Phase 4.5: add organizations listed in the directory (such as the consulting firm) to an existing database.
    Existing accounts are never changed. New temporary passwords go to a new private file, never the screen."""
    import json
    from datetime import datetime
    from . import accounts
    store = accounts.Store(settings.accounts)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    note = settings.accounts.with_name(f"practice-logins-added-{stamp}.md")
    if note.exists() or note.is_symlink():
        raise ValueError("a practice login file with this name exists; try again in a second")
    logins = store.seed_missing(json.loads(settings.directory.read_text(encoding="utf-8")), config.DATA_FOLDERS)
    if not logins:
        print("Every organization in the directory is already in the accounts database; nothing added.")
        return None
    _write_logins(note, logins)
    print(f"Added {len(logins)} fictional practice accounts. Temporary passwords: {note}")
    return note


def manage_accounts(settings, args):
    from . import accounts
    if args.action == "seed":
        seed_accounts(settings)
        return
    if args.action == "add-missing":
        add_missing_accounts(settings)
        return
    if not settings.accounts.is_file():
        raise ValueError("no accounts yet; run python3 -m throughline accounts seed")
    store = accounts.Store(settings.accounts)
    if args.action == "list":
        for org in store.organizations():
            print(f"{org['id']} | {org['name']} | {'operator' if org['operator'] else 'client'} | "
                  f"{org['admins'] or 0} admin(s), {org['employees'] or 0} employee(s)")
            for user in store.members(org["id"]):
                flags = [f for f, on in (("two-step", user["two_step"]), ("must change password", user["must_change"]),
                                         ("disabled", user["disabled"])) if on]
                print(f"    {user['username']} · {user['role']} · {', '.join(user['scopes']) or '-'}"
                      f"{' · ' + ', '.join(flags) if flags else ''}")
        return
    match = next((u for o in store.organizations() for u in store.members(o["id"])
                  if u["username"] == (args.username or "").lower()), None)
    if not match:
        raise ValueError("no such username; see python3 -m throughline accounts list")
    made = store.reset_sign_in("command line", match["id"])
    print(f"Temporary password for {match['username']} (shown once; two-step turned off): {made['temporary_password']}")


def serve(settings):
    from . import server
    seed_accounts(settings, quiet=True)
    if settings.verify_on_start:
        if not (settings.data / DB).is_file():
            raise ValueError("first run python3 -m throughline demo (or set THROUGHLINE_VERIFY_ON_START=0)")
        check(settings.data)
        print("OK: fictional batch matches a fresh run.")
    httpd = server.Server(settings)
    stop = threading.Event()
    if settings.autotest_minutes:
        threading.Thread(target=server.schedule, args=(httpd.app, settings.autotest_minutes, stop),
                         name="throughline-schedule", daemon=True).start()
        print(f"Auto-tests every {settings.autotest_minutes} minutes → {settings.report_dir}")
    print(f"ThroughLine fictional workspace on {httpd.url} (this computer only). Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        stop.set()
        httpd.server_close()


def keep_up(settings, action):
    from . import keepalive
    if action == "run":
        keeper = keepalive.Keeper(settings)
        try:
            keeper.run()
        except keepalive.AlreadyRunning as exc:
            raise ValueError(str(exc)) from None
        return
    if action == "install":
        path = keepalive.install(settings)
        print(f"Keep-alive installed: {path}")
        print("It starts now and at every login, and watches http://"
              f"{settings.host}:{settings.port}. Checking that it answers…", flush=True)
        import time
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline:
            found = keepalive.read(settings)["status"]
            if found and found.get("keeper_running") and found["state"] == "up":
                break
            time.sleep(1)
    elif action == "uninstall":
        removed = keepalive.uninstall(settings)
        print("Keep-alive removed; it no longer starts at login." if removed else "The keep-alive was not installed.")
        print("A server it started has stopped. A server started another way keeps running.")
        return
    found = keepalive.read(settings, limit=8)
    status = found["status"]
    if found["installed"] is not None:
        print(f"Login agent installed: {'yes' if found['installed'] else 'no'} · "
              f"loaded by macOS: {'yes' if keepalive.loaded() else 'no'}")
    if not status:
        print("No keep-alive record yet. Start it with: python3 -m throughline keepalive install")
        return
    print(f"Workspace {status['url']}: {status['state'].upper()} since {status['since']} UTC · "
          f"watched by keep-alive process {status['keeper_pid']} "
          f"({'last check ' + str(status['checked_seconds_ago']) + ' s ago' if status['keeper_running'] else 'not running'})")
    if status["owner"]:
        print(f"Server started by: {status['owner']}" + (f" (process {status['server_pid']})" if status["server_pid"] else ""))
    print(f"Restarts in the last 24 hours: {status['restarts_24h']}")
    if status["out_of_date"]:
        print("Note: the running server uses older code than the files on disk. Restart it to apply the update.")
    print("Recent events (UTC):")
    for event in found["events"]:
        print(f"  {event['at']} {event['event']}{': ' + event['detail'] if event['detail'] else ''}")


def pipeline_run(settings, args):
    """Phase 3 for the fictional property firm's own folder."""
    from . import intake, messy, orchestrator
    folder = settings.data
    if args.command == "intake" and args.action == "prepare":
        made = messy.prepare(folder / intake.FOLDER / "incoming", args.cutoff)
        print(f"Placed {len(made)} practice deliveries from three fictional source systems in "
              f"{folder / intake.FOLDER / 'incoming'}. Run python3 -m throughline run to take them in.")
        return
    if args.command == "intake":
        rows = intake.deliveries(folder)
        if not rows:
            print("No deliveries checked yet.")
        for d in rows:
            print(f"#{d['id']} {d['name']} · {d['cutoff'] or 'no cutoff'} · {d['status'].upper()} · {d['processing_ms']} ms")
            for p in d["problems"]:
                print(f"    {p['message']}\n      What to fix: {p['fix']}")
        return
    try:
        result = orchestrator.run(folder, "FICTIONAL", "Terminal", report_dir=settings.report_dir)
    except orchestrator.Busy as exc:
        print(exc)
        sys.exit(1)
    labels = dict(orchestrator.STAGES)
    print(f"Run #{result['id']}: {result['status'].upper()} in {result['duration_ms'] / 1000:.1f} s")
    for s in result["stages"]:
        print(f"  {s['status'].upper():7} {labels[s['stage']]} ({s['duration_ms']} ms) {s['detail']}")
    for d in intake.deliveries(folder, limit=len(result["inputs"]) or 1):
        if d["run_id"] == result["id"] and d["problems"]:
            print(f"Held: {d['name']}")
            for p in d["problems"]:
                print(f"    {p['message']}\n      What to fix: {p['fix']}")
    print(result["message"])
    if result["recovery"]:
        print("Next:", result["recovery"])
    if result["status"] not in ("success", "held"):
        sys.exit(1)


def automate(folder, status_only):
    if status_only:
        runs = automation.summary(folder)["runs"]
        if not runs:
            print("No reporting runs yet. Prepare the fictional deliveries, then run python3 -m throughline automate.")
    else:
        print("Backtesting 3 times in disposable copies before the live run…", flush=True)
        runs = [automation.run(folder, monitor=True)]
    labels = dict(automation.BACKTESTS)
    for run in runs:
        elapsed = "—" if run["duration_ms"] is None else f"{run['duration_ms'] / 1000:.2f} s"
        cutoff = f" · cutoff {run['cutoff']}" if run["cutoff"] else ""
        print(f"#{run['id']} {run['started_at']} · {run['actor']} · {run['status'].upper()} · "
              f"{automation.STEPS[run['step']]}{cutoff} · {elapsed} · {run['added']} new deliveries")
        for test in run.get("backtests", []) if not status_only or run is runs[0] else []:
            print(f"    Backtest {test['attempt']} of {len(automation.BACKTESTS)} · {labels[test['scenario']]} · "
                  f"{test['status'].upper()} · {test['duration_ms'] / 1000:.2f} s · {test['added']} new deliveries")
        if run["message"]:
            print(run["message"])
        if run["recovery"]:
            print("Next:", run["recovery"])
    if not status_only:
        if runs[0]["status"] != "success":
            sys.exit(1)
        print("Open", (folder / "history" / "index.html").as_uri())
        followed = runs[0].get("monitoring")
        if followed is None:
            print("KPI monitoring did not start: another task holds the workflow lock. Run python3 -m throughline monitor.")
            sys.exit(1)
        print("KPI monitoring after this run:")
        show_monitoring([followed], False)
        if followed["status"] != "success":
            sys.exit(1)


def show_monitoring(runs, status_only):
    labels = dict(alerts.BACKTESTS)
    for run in runs:
        elapsed = "—" if run["duration_ms"] is None else f"{run['duration_ms'] / 1000:.2f} s"
        print(f"#{run['id']} {run['started_at']} · {run['actor']} · {run['status'].upper()} · "
              f"{alerts.STEPS.get(run['step'], run['step'])} · {elapsed}")
        for test in run.get("backtests", []) if not status_only or run is runs[0] else []:
            print(f"    Backtest {test['attempt']} of {len(alerts.BACKTESTS)} · {labels[test['scenario']]} · "
                  f"{test['status'].upper()} · {test['duration_ms'] / 1000:.2f} s")
        if run["message"]:
            print(run["message"])
        if run["recovery"]:
            print("Next:", run["recovery"])


def monitor(folder, status_only):
    """Phase 2: evaluate the KPI rules on every verified cutoff, after three backtests."""
    if status_only:
        runs = alerts.summary(folder)["runs"]
        if not runs:
            print("No monitoring runs yet. Run python3 -m throughline automate, or python3 -m throughline monitor.")
    else:
        print("Backtesting 3 times in disposable copies before updating alerts…", flush=True)
        runs = [alerts.run(folder)]
    show_monitoring(runs, status_only)
    everything = [s["scope"] for s in results.snapshot(folder / DB)["scopes"]] if (folder / DB).is_file() else []
    found = alerts.overview(folder, everything or ["R01", "R02", "A01", "C01", "M01-U", "M01-A"])
    if found["latest_cutoff"]:
        last = found["history"][-1]
        print(f"Latest cutoff {found['latest_cutoff']}: {last['checks']} checks · {last['problem']} operational problems · "
              f"{last['missing']} missing information · {last['withheld']} withheld · {last['no_action']} no action needed")
        for a in found["alerts"]:
            state = "" if a["present"] else " · not detected at the latest cutoff"
            print(f"  #{a['id']} {a['priority'].upper():6} {a['status_label']:12} {a['scope']:5} {a['title']}{state}")
    if not status_only and runs[0]["status"] != "success":
        sys.exit(1)


def run_policies_cli(args, parser):
    """TL-GOV-006 read-only CLI: list controls, print a client charter, validate a URL, or run the fictional Tier 1 demo."""
    from . import policies, risk_engine

    if args.action == "controls":
        cat = policies.list_control_points()
        print(f"ThroughLine TL-GOV-006 Control Points (v{cat['policy_version']}) · {cat['count']} active refusals")
        for c in cat["controls"]:
            print(f"  {c['id']:12} | {c['stage']} | {c['statement']}")
        return

    if args.action == "charter":
        ch = policies.export_control_charter(args.org)
        print(f"Control-Point Charter · {ch['organization']} (policy v{ch['policy_version']})")
        for item in ch["commitments"]:
            print(f"  [{item['control_id']}] {item['commitment']}")
        print(f"Note: {ch['disclaimer']}")
        return

    if args.action == "check-url":
        if not args.url:
            parser.error("policies check-url needs --url https://...")
        res = policies.validate_public_regulatory_url(args.url)
        print(f"Verdict: {res['verdict'].upper()} · host={res.get('host', '—')} · controls={','.join(res['control_ids']) or 'none'}")
        for r in res["reasons"]:
            print(f"  - [{r['control_id']}] {r['message']} Fix: {r['fix']}")
        print(res["reference_only_notice"])
        if res["verdict"] != "allow":
            sys.exit(1)
        return

    # action == "demo" (fictional Tier 1 walkthrough)
    print("ThroughLine Tier 1 Deterministic Engine Demo (Fictional data · zero AI / zero MCP active)")
    print("-" * 86)
    print("1) TL-GOV-006 Intake & Lifecycle Control Points:")
    intake_cases = [
        ("Clean P&L ('Payment processing fees')",
         policies.screen_intake(["Category", "Amount"], [["Payment processing fees", 4200]], allowed_fields=["Category", "Amount"])),
        ("Credit card value (Luhn)",
         policies.screen_intake(["Code", "Ref"], [["C01", "4532-0151-1283-0366"]], allowed_fields=["Code", "Ref"])),
        ("Patient Name / PHI column",
         policies.screen_intake(["Patient Name", "Visits"], [["Fictional", 8]], allowed_fields=["Patient Name", "Visits"])),
    ]
    for label, v in intake_cases:
        print(f"  {v.verdict.upper():5} | {label:38} | control: {v.control}")

    gate_cases = [
        ("Missing 4th-party NDA", policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "FICT", "action": "ingest_client_financials",
            "nda_flowdown_confirmed": False, "lifecycle_stage": "1. Policy & Scope Definition"})),
        ("AI edits math code", policies.evaluate_policy_gate({
            "actor_type": "agent", "agent_id": "TL-ANL-DRAFT", "organization": "FICT",
            "action": "modify_formula", "mcp_verified": True, "lifecycle_stage": "3. Deterministic Modeling"})),
        ("Delete before SEC archive", policies.evaluate_policy_gate({
            "actor_type": "human", "organization": "FICT", "action": "delete_working_copies",
            "regulated_books_and_records": True, "archive_handover_confirmed": False,
            "lifecycle_stage": "7. Retention, Revocation & Retirement"})),
    ]
    for label, res in gate_cases:
        print(f"  {res['verdict'].upper():5} | {label:38} | control: {', '.join(res['control_ids']) or 'none'}")

    print("\n2) Locked Tier 1 Decimal σ, ERM Score & Illustrative CIS ROI (Fictional):")
    sec = policies.score_risk([22, 24, 25, 29, 34, 41], adverse="up", bands=policies.FICTIONAL_BANDS)
    erm = risk_engine.erm_risk_score([5, 4, 4, 4], likelihood=5)
    print(f"  Sector Exposure (up):   prior μ={sec['mean']:.1f}%, σ=±{sec['sigma']:.2f}, latest={sec['current']:.0f}%, "
          f"z=+{sec['z']:.2f}σ ({sec['band']}) · ERM {erm['score']}/100 ({erm['tier_label']})")

    mgn = policies.score_risk([56, 55, 54, 52, 49, 45], adverse="down", bands=policies.FICTIONAL_BANDS)
    print(f"  Gross Margin (down):    prior μ={mgn['mean']:.1f}%, σ=±{mgn['sigma']:.2f}, latest={mgn['current']:.0f}%, "
          f"z={mgn['z']:.2f}σ / adverse=+{mgn['adverse_z']:.2f}σ ({mgn['band']})")

    flt = policies.score_risk([0, 0, 0, 0, 0, 1], adverse="up", bands=policies.FICTIONAL_BANDS)
    print(f"  Flat Privacy Baseline:  prior μ={flt['mean']:.1f}, σ={flt['sigma']:.2f}, latest={flt['current']:.0f}, "
          f"z={flt['z']}, band={flt['band']} ({flt['status']})")

    roi_ok = risk_engine.risk_reduction_roi(35000, 5, 60, 25000)
    roi_zero = risk_engine.risk_reduction_roi(35000, 5, 60, 0)
    print(f"  CIS ROI (Phishing):     ALE=${roi_ok['ale']:,.0f}, Avoided=${roi_ok['avoided_loss']:,.0f}, "
          f"Net=${roi_ok['net_benefit']:,.0f}, ROI=+{roi_ok['roi_pct']:.0f}% ({roi_ok['verdict']})")
    print(f"  CIS ROI ($0 Cost Test): status={roi_zero['status']} ({roi_zero['verdict']})")


def main():
    parser = argparse.ArgumentParser(description="ThroughLine · offline fictional property exercise")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="generate the sample files, database and report")
    commands.add_parser("check", help="compare the saved batch with a fresh run")
    prepare = commands.add_parser("prepare", help="create missing fictional deliveries in the local inbox")
    prepare.add_argument("--layout", choices=delivery.LAYOUTS, help="default: alternate layouts")
    prepare.add_argument("--replace", action="store_true", help="restore the generated inbox files")
    ingest = commands.add_parser("ingest", help="append a fictional delivery or all three in order")
    ingest.add_argument("cutoff", nargs="?", choices=delivery.cutoffs())
    commands.add_parser("history", help="list accepted deliveries and rebuild their dated reports")
    commands.add_parser("check-history", help="audit history, incoming files and saved reports")
    workflow = commands.add_parser("automate", help="load and verify all prepared fictional reports in one run")
    workflow.add_argument("--status", action="store_true", help="show recent runs without starting a new one")
    watch = commands.add_parser("monitor", help="evaluate the KPI monitoring rules on every verified cutoff")
    watch.add_argument("--status", action="store_true", help="show recent monitoring runs and current alerts")
    commands.add_parser("serve", help="start the local interactive workspace (settings from THROUGHLINE_* variables)")
    keep = commands.add_parser("keepalive", help="keep the workspace running: health checks and restarts on this computer")
    keep.add_argument("action", choices=["install", "status", "uninstall", "run"],
                      help="install (macOS: now and at every login), status, uninstall, or run in this terminal")
    acc = commands.add_parser("accounts", help="seed, list or reset the local practice accounts, or add missing organizations")
    acc.add_argument("action", choices=["seed", "list", "reset", "add-missing"])
    acc.add_argument("username", nargs="?", help="for reset: the account to give a new temporary password")
    auto = commands.add_parser("autotest", help="run every check and write an issue report on this device")
    auto.add_argument("--url", help="check a server that is already running, such as http://127.0.0.1:8765")
    auto.add_argument("--no-server", action="store_true", help="skip the live server checks")
    keep_copy = commands.add_parser("backup", help="make, check or restore a verified backup (on demand only)")
    keep_copy.add_argument("action", choices=["create", "verify", "restore"])
    keep_copy.add_argument("path", nargs="?", help="for verify and restore: the backup folder")
    keep_copy.add_argument("--to", help="for create: an existing folder outside the project, ideally on an encrypted drive")
    keep_copy.add_argument("--into", help="for restore: a new or empty folder; the workspace is never overwritten")
    take = commands.add_parser("intake", help="Phase 3: prepare practice exports in the intake folder, or show deliveries")
    take.add_argument("action", choices=["prepare", "status"])
    take.add_argument("--cutoff", action="append", choices=delivery.cutoffs(),
                      help="for prepare: only this weekly cutoff (repeat for more); default all three")
    commands.add_parser("run", help="Phase 3: intake, validation, 3 backtests, reporting, monitoring and issue report")
    commands.add_parser("release", help="Phase 3: pre-release check; only passing code replaces the running workspace")
    eng = commands.add_parser("engagements", help="Phase 4.5: prepare fictional client exports, build the demo or show status")
    eng.add_argument("action", choices=["prepare", "demo", "status"])
    caps = commands.add_parser("capabilities", help="Phase 3.5: check the capability registry, or regenerate its table")
    caps.add_argument("action", choices=["check", "render"])
    pol = commands.add_parser("policies", help="TL-GOV-006: list control points, print charter, check a URL, or run the Tier 1 demo")
    pol.add_argument("action", choices=["controls", "charter", "check-url", "demo"])
    pol.add_argument("--org", default="Fictional Advisory Client", help="for charter: client or organization name")
    pol.add_argument("--url", help="for check-url: public https:// URL to validate against the regulatory allowlist")
    lrn = commands.add_parser("learn", help="TL-ANL-008: run the fictional Continuous Learning Engine & Calibration Ledger demo or show status")
    lrn.add_argument("action", choices=["demo", "status"])
    lrn.add_argument("--scope", help="for status: filter by scope (e.g., ENG-101 or ENG-201)")
    commands.add_parser("mcp-sandbox", help="TL-GOV-002: run the offline fictional Sandbox MCP Adapter drill (zero network sockets)")
    mcpl = commands.add_parser("mcp-local", help="TL-GOV-002 Stage B: authenticated local-AI-first loopback & stdio MCP server (fictional only)")
    mcpl.add_argument("action", choices=["check", "stdio", "serve", "eval-ollama"],
                      help="check: Stage B certification; stdio: JSON-RPC over stdin/stdout; serve: 127.0.0.1 server; eval-ollama: timed local Ollama draft")
    mcpl.add_argument("--scope", default="ENG-101", help="fictional scope for stdio, serve, or eval-ollama (default ENG-101)")
    mcpl.add_argument("--port", type=int, default=8775, help="for serve: loopback port on 127.0.0.1 (default 8775)")
    mcpl.add_argument("--model", default="qwen3:4b-instruct", help="for eval-ollama: local Ollama model name (default qwen3:4b-instruct)")
    mcpl.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="for eval-ollama: loopback Ollama URL only")
    read = commands.add_parser("review", help="read eight routine intake weeks using sql/review.sql")
    read.add_argument("scope", choices=["R01", "R02", "A01"])
    read.add_argument("--as-of", choices=delivery.cutoffs(), help="use an accepted historical cutoff")
    args = parser.parse_args()
    if sqlite3.sqlite_version_info < (3, 28, 0):
        parser.error("use Python with SQLite 3.28 or newer for SQL window functions")
    try:
        settings = config.load()
        folder = settings.data
        if args.command == "automate":
            return automate(folder, args.status)
        if args.command == "monitor":
            return monitor(folder, args.status)
        if args.command in ("intake", "run"):
            return pipeline_run(settings, args)
        if args.command == "capabilities":
            from . import capabilities
            return capabilities.main(args.action)
        if args.command == "policies":
            return run_policies_cli(args, parser)
        if args.command == "learn":
            from . import learning_engine
            learn_dir = folder / "learning"
            if args.action == "demo":
                res = learning_engine.run_fictional_demo(learn_dir)
                print("ThroughLine Continuous Learning Engine & Always-On Calibration Ledger (Fictional Tier 1 Demo)")
                print(f"  ENG-101 (Fictional Services Co.): {res['eng_101_run']['message']}")
                print(f"  ENG-201 (Fictional Studio LLC):   {res['eng_201_run']['message']}")
                s = res["summary"]
                print(f"  Ledger counts: {s['counts']['signals']} signals, {s['counts']['calibrations']} calibrations, "
                      f"{s['counts']['proposals']} proposals · digest {s['state_digest'][:12]}")
                if s["calibration_metrics"]["mean_pct_error"] is not None:
                    print(f"  Calibration accuracy: MAE={s['calibration_metrics']['mean_abs_error']}, "
                          f"MAPE={s['calibration_metrics']['mean_pct_error']}%, "
                          f"interval coverage={s['calibration_metrics']['interval_coverage_pct']}%")
                for sig in s["signals"]:
                    print(f"    [{sig['scope']}] {sig['detector']} ({sig['metric']}): {sig['status']} · "
                          f"band={sig['band_status']} · provisional={sig['provisional']}")
                return
            ledger = learning_engine.CalibrationLedger(learn_dir / learning_engine.DB)
            snap = ledger.summary(scope=args.scope)
            print(f"Calibration Ledger ({snap['scope']}) · engine {snap['engine_version']} · "
                  f"{snap['counts']['signals']} signals, {snap['counts']['calibrations']} calibrations, "
                  f"{snap['counts']['pending_proposals']} pending proposals")
            for sig in snap["signals"]:
                print(f"  {sig['signal_id']} | {sig['scope']} | {sig['detector']} | {sig['status']} | {sig['band_status']}")
            return
        if args.command == "mcp-sandbox":
            from . import mcp_sandbox
            sandbox_dir = folder / "mcp_sandbox"
            res = mcp_sandbox.run_sandbox_demo(sandbox_dir)
            print("ThroughLine Offline Fictional Sandbox MCP Adapter (Stage A — Zero Network Exposure)")
            print(f"  Protocol: {res['initialize']['result']['protocolVersion']} · "
                  f"tools listed: {res['tools_listed']} · audit entries: {res['audit_entries']}")
            print(f"  ENG-101 signals read via MCP: {res['eng_101_signals_count']} · "
                  f"calibrations: {res['eng_101_calibration']['counts']['calibrations']}")
            for label, passed in res["checks"].items():
                print(f"    [{'PASS' if passed else 'FAIL'}] {label}")
            if not all(res["checks"].values()):
                sys.exit(1)
            return
        if args.command == "mcp-local":
            from . import learning_engine, mcp_local, mcp_sandbox
            if args.action == "check":
                res = mcp_local.run_stage_b_certification()
                print(f"ThroughLine Stage B Local-AI-First MCP Certification ({res['passed']}/{res['total']} passed · "
                      f"loopback {res['loopback_roundtrip_ms']} ms · local_ai_only={res['local_ai_only']})")
                for label, passed in res["checks"].items():
                    print(f"    [{'PASS' if passed else 'FAIL'}] {label}")
                if not res["all_passed"]:
                    sys.exit(1)
                return
            if args.action == "eval-ollama":
                print(f"=== Streaming Ollama ({args.model}) via Stage B Local MCP ({args.scope}) ===\n", flush=True)
                res = mcp_local.eval_ollama(
                    args.model, scope=args.scope, ollama_url=args.ollama_url, stream=True,
                )
                print(f"\n\n=== Finished in {res['elapsed_s']:.2f}s ({res['word_count']} words) ===")
                for label, passed in res["checks"].items():
                    print(f"    [{'PASS' if passed else 'FAIL'}] {label}")
                return
            stage_b_dir = folder / "mcp_stage_b"
            learning_engine.run_fictional_demo(stage_b_dir)
            session = mcp_sandbox.SandboxSession(
                session_id="stageb-cli",
                agent_id="TL-CON-014",
                organization="ADVISORY",
                role="org_analyst",
                allowed_scopes=(args.scope,),
                sensitivity_tier="high_sensitivity",
                destination="local_ai",
                engagement_id=args.scope,
            )
            ledger_path = stage_b_dir / learning_engine.DB
            audit_path = stage_b_dir / "stage_b_mcp_audit.sqlite"
            if args.action == "stdio":
                adapter = mcp_sandbox.SandboxMCPAdapter(session, ledger_path=ledger_path, audit_log_path=audit_path)
                mcp_local.serve_stdio(adapter)
                return
            tokens = mcp_local.LocalTokenStore()
            token = tokens.issue(session, ledger_path=ledger_path, audit_log_path=audit_path)
            srv = mcp_local.LoopbackMCPServer(tokens, host="127.0.0.1", port=args.port)
            print(f"ThroughLine Stage B Local-AI Loopback MCP Server (fictional only) on {srv.base_url}/mcp",
                  file=sys.stderr)
            print(f"Scope: {args.scope} · local_ai only · TTL {mcp_local.DEFAULT_TTL_SECONDS}s · Ctrl+C to stop",
                  file=sys.stderr)
            print(f"One-time Bearer token (local session only): {token}", file=sys.stderr, flush=True)
            try:
                srv.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                srv.close()
            return
        if args.command == "release":
            from . import release
            return release.main([])
        if args.command == "keepalive":
            return keep_up(settings, args.action)
        if args.command == "backup":
            from . import backup
            if args.action == "create":
                if not args.to:
                    parser.error("backup create needs --to FOLDER")
                made = backup.create(folder, args.to)
                print(f"Verified backup: {made}")
                print("Every database, report and source file matched the workspace and every dated report rebuilt. "
                      "Practice logins and issue reports were left out. Encryption of the drive is not checked.")
            elif not args.path:
                parser.error(f"backup {args.action} needs the backup folder")
            elif args.action == "verify":
                made = backup.verify(args.path)
                print(f"OK: backup from {made['created_at']} matches its manifest ({len(made['files'])} files) and "
                      f"rebuilds {made['cutoffs']} dated reports.")
            else:
                if not args.into:
                    parser.error("backup restore needs --into NEW_FOLDER")
                backup.restore(args.path, args.into)
                print(f"Restored and checked in {args.into}. The workspace was not touched. To use it, stop the "
                      "keep-alive, set THROUGHLINE_DATA to that folder, start again and run the auto-test.")
            return
        if args.command == "engagements":
            from . import accounts, engagements
            if not settings.accounts.is_file():
                parser.error("first run python3 -m throughline accounts seed")
            store = accounts.Store(settings.accounts)
            try:
                if args.action == "prepare":
                    engagements.prepare(store, settings.data)
                elif args.action == "demo":
                    engagements.demo(store, settings.data, report_dir=settings.report_dir)
                    print("Demo ready. Sign in as advisory.partner, or see docs/phase-4.5/README.md for the walkthrough.")
                else:
                    for org in store.organizations():
                        for e in store.engagements(org["id"]):
                            held = ", ".join(c["username"] for c in e["consultants"] if c["access"]) or "no consultant"
                            print(f"{e['id']} | {e['client_name']} | {e['title']} | {e['status']} | {held}")
            except (engagements.EngagementError, accounts.AccountError) as exc:
                parser.exit(1, f"ThroughLine: {exc}\n")
            return
        if args.command in ("serve", "autotest", "accounts"):
            from . import autotest
            if args.command == "accounts":
                manage_accounts(settings, args)
                return
            if args.command == "serve":
                serve(settings)
                return
            if args.url:
                from urllib.parse import urlsplit
                if not config.is_loopback(urlsplit(args.url).hostname or ""):
                    parser.error("--url must point to this computer (127.0.0.1 or localhost)")
            report = autotest.run(settings, url=args.url, live=not args.no_server)
            if args.url:
                print("Note: --url runs only the checks that need no account; role checks use a private copy.")
            for item in report["checks"]:
                print(f"{item['status'].upper():4} {item['name']}: {item['summary']}")
            print(f"{report['status'].upper()}: {report['counts']['pass']} passed, {report['counts']['fail']} failed, "
                  f"{report['counts']['skip']} skipped. Report: {settings.report_dir / 'latest.md'}")
            sys.exit(0 if report["status"] == "pass" else 1)
        if args.command == "demo":
            data = demo(folder)
            with closing(results.reader(folder / DB)) as db:
                for row in db.execute("SELECT * FROM sources ORDER BY filename"):
                    print(f"Fictional {row['filename']}: {row['source_rows']:,} rows → {row['loaded_rows']:,} loaded")
            print(f"OK: {len(data['monthly'])} property months. Open {(folder / 'index.html').as_uri()}")
        elif args.command == "prepare":
            with closing(automation.claim(folder)):
                delivery.prepare(folder / "inbox", args.layout, args.replace)
            print("Fictional inbox:", folder / "inbox")
        elif args.command == "ingest":
            with closing(automation.claim(folder)):
                for day in [args.cutoff] if args.cutoff else delivery.cutoffs():
                    added = history.ingest(folder, day)
                    print(f"Fictional {day}: {'accepted' if added else 'already loaded; no rows added'}")
        elif args.command in ("history", "check-history"):
            verify = args.command == "check-history"
            with closing(automation.claim(folder)):
                receipts = historical_reports(folder, verify)
            print("Fictional cutoff | layout | requests (+new) | events (+new) | property months")
            for r in receipts:
                print(f"{r['stop_exclusive'][:10]} | {r['layout']} | {r['requests']} (+{r['new_requests']}) "
                      f"| {r['events']} (+{r['new_events']}) | {r['property_months']}")
            if verify:
                print(f"OK: {len(receipts)} accepted deliveries match the source receipts and dated reports.")
            else:
                print("Open", (folder / "history" / "index.html").as_uri())
        elif args.command == "review" and args.as_of:
            with history.archive(folder) as db, history.as_of(db, args.as_of) as dated:
                review(dated, args.scope)
        elif not (folder / DB).is_file():
            parser.error("first run python3 -m throughline demo")
        elif args.command == "check":
            check(folder)
            print("OK: fictional exports, SQLite records and reports match a fresh run.")
        else:
            check(folder)
            with closing(results.reader(folder / DB)) as db:
                review(db, args.scope)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f"ThroughLine: {exc}\n")


if __name__ == "__main__":
    main()
