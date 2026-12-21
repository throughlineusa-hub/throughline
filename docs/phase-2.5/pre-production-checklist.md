# ThroughLine | Pre-production requirements checklist

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Requirements, nothing here is approved or built · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

Everything below must be true, with evidence, before ThroughLine touches real client data or serves anyone outside this computer. Each item needs its own founder decision in the [decision log](../../business/decision-log.md). The [integrity assessment](integrity-assessment.md#7-readiness) shows current readiness.

## Before a pilot with real data

- [ ] **Authority:** a founder decision and a written client agreement covering the approved fields, purpose, storage, retention, deletion and who may see what ([property data limits](../../business/decision-log.md#2026-12-19--property-data-and-review-boundaries)).
- [ ] **Security review:** an independent professional review and penetration test of sign-in, sessions, isolation, error handling and the server, with findings fixed or accepted in writing.
- [ ] **Encryption:** disk encryption confirmed on every computer holding client data; encryption for any copy that leaves the computer.
- [ ] **Backup and recovery:** the [on-demand backup](#on-demand-backup-approved) run on a schedule the founders agree, on an encrypted drive, with a tested restore and an agreed maximum data loss.
- [ ] **Rule settings:** chosen with the client after reviewing its own history, recorded as the client's decision, never as targets. The four December 21 rule changes and the [one-better-month allowance](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide) reviewed against the client's history.
- [ ] **Small groups:** the client's minimum group size and disclosure rules agreed and tested.
- [ ] **Importer:** a separate, read-only importer for the approved source with reconciliation, receipts and refusal of incomplete or changed inputs, tested on simulated pages before live use.
- [ ] **Delivery:** reports delivered only through the firm's approved portals, restricted to each owner or board's scope ([who can see what](../../business/mvp-skeleton.md#who-can-see-what)).
- [ ] **People:** analyst review of every finding before release; named owners for incidents and support.
- [ ] **Portability:** the full check list passes on each computer used, recorded in the [machine guide](../running-on-different-machines.md).
- [ ] **Release:** the [release procedure](release-procedure.md) followed for the pilot build.

## Before production

- [ ] Platform stack chosen after the pilot ([offer and delivery](../../business/decision-log.md#2026-12-19--offer-and-delivery)).
- [ ] Hosting, monitoring, logging retention, patching and incident response designed and tested.
- [ ] Certification or audit appropriate to the clients served.
- [ ] Performance measured at real volumes.
- [ ] Support and service levels written and priced ([pricing](../../business/pricing.md)).

## On-demand backup (approved)

**Approved and built on December 21, 2026** ([decision](../../business/decision-log.md#2026-12-21--on-demand-verified-backup)). It runs only when a person runs it.

```sh
python3 -m throughline backup create --to "/Volumes/YOUR ENCRYPTED DRIVE/ThroughLine"
python3 -m throughline backup verify "/Volumes/YOUR ENCRYPTED DRIVE/ThroughLine/ThroughLine-backup-…"
python3 -m throughline backup restore "/Volumes/…/ThroughLine-backup-…" --into "$HOME/ThroughLine restored"
```

- **What it copies:** every workspace database through SQLite's online backup, the dated reports, the source and inbox files. Never `practice-logins.md` or issue reports.
- **How it is checked:** the copy must match the workspace exactly, every dated report must rebuild from the copied history, and a manifest records every file's fingerprint. `verify` refuses a backup with any changed, missing or added file.
- **Where:** a folder outside the project, ideally on an encrypted drive. The command refuses folders inside the project or workspace, and cannot check encryption.
- **Restore:** only into a new empty folder, never over the workspace. Then stop the keep-alive, point `THROUGHLINE_DATA` at the restored folder, start it again and run the auto-test.
- **Measured on fictional data:** about 4.1 MB; backup 1.1 s, verify 1.0 s, restore 1.1 s on one Mac.
- **Data loss:** anything written after the last verified backup. No schedule or off-site copy is enabled.

Before a pilot: decide how often to run it, who keeps the drive and whether an off-site copy is needed.
