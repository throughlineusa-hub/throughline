# ThroughLine | Pre-production requirements checklist

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Requirements, nothing here is approved or built · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

Everything below must be true, with evidence, before ThroughLine touches real client data or serves anyone outside this computer. Each item needs its own founder decision in the [decision log](../../business/decision-log.md). The [integrity assessment](integrity-assessment.md#7-readiness) shows current readiness.

## Before a pilot with real data

- [ ] **Authority:** a founder decision and a written client agreement covering the approved fields, purpose, storage, retention, deletion and who may see what ([property data limits](../../business/decision-log.md#2026-12-19--property-data-and-review-boundaries)).
- [ ] **Security review:** an independent professional review and penetration test of sign-in, sessions, isolation, error handling and the server, with findings fixed or accepted in writing.
- [ ] **Encryption:** disk encryption confirmed on every computer holding client data; encryption for any copy that leaves the computer.
- [ ] **Backup and recovery:** an approved backup (see below), a tested restore with measured recovery time and an agreed maximum data loss.
- [ ] **Rule settings:** chosen with the client after reviewing its own history, recorded as the client's decision, never as targets. The four [rule limitations](integrity-assessment.md#4-independent-validation) decided.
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

## Proposed backup for founder approval

**Not enabled.** This is a proposal only.

- **What:** an on-demand command, run by the founder, that copies the fictional firm's databases with SQLite's online backup, copies reports and the rule file, then verifies the copy exactly as the [recovery exercise](recovery-exercise.md) does before declaring it good.
- **Where:** a folder on an encrypted external drive kept by the founder. No cloud service, no schedule, no client data until separately approved.
- **Measured cost on fictional data:** about 4 MB and under 2 seconds per copy including verification.
- **Data loss:** anything written after the last verified copy.
- **What would justify approving it:** the first real client data, or more than one person relying on the workspace.
