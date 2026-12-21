# ThroughLine | Remaining-risk register

**Version:** 1.2 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

Risks that remain after Phase 2.5, highest priority first. **Priority** combines the harm to a buyer's decision with how likely it is once real data is involved. **Owner** is who decides the next step. Fixed defects are in the [integrity assessment](integrity-assessment.md#confirmed-defects-fixed-in-this-milestone).

| # | Risk | Type | Priority | Owner | What reduces it | Decision needed |
|---:|---|---|---|---|---|---|
| 1 | No independent professional security review or penetration test. | Security | High before pilot | Founder | Engage a reviewer before real data. | Yes: budget and timing |
| 2 | Backups run only when someone remembers; the drive's encryption is not checked and nothing is kept off-site. | Recovery | High before pilot | Founder | Agree a backup routine and an encrypted drive; confirm disk encryption on both Macs. | Yes: routine and drive |
| 3 | ~~A slide interrupted by one better month is not flagged.~~ Closed December 21, 2026: the founder [allowed one better month](../../business/decision-log.md#2026-12-21--one-better-month-in-a-slow-slide). Remaining risk: the allowance is tested on fictional cases only. | Rule limitation | Low | Client | Review slide alerts against the first client's history. | No |
| 4 | The four December 21 rule changes (longer trend, seasonal check, robust baseline, open-work rule) are tested on fictional cases only; the seasonal check cannot run until 16 months exist. | Rule limitation | Medium | Analyst with client | Review alerts from the new checks against the client's history at pilot start. | At pilot start |
| 5 | Monthly checks need every month in the window known; one missing month holds the comparison. | Data | Low | Analyst | Expected behavior; ask the source for the gap. | No |
| 6 | Open work is counted per intake week at that week's cutoff; requests open for many weeks are not totaled. | Rule limitation | Low | Founder | Add a total-backlog measure if the client tracks it. | Later |
| 7 | Rule settings are teaching values never checked against a real client's history. | Data | Medium | Client with analyst | Choose settings with the client after reviewing its own history. | At pilot start |
| 8 | Tested on one ARM64 Mac only (Python 3.12.7 fully; 3.9.6 partly). | Portability | Medium | Richard and Lloyd | Run the [machine guide](../running-on-different-machines.md) checks on the second Mac. | No |
| 9 | Small counts such as one canceled request appear in groups of five or more. | Privacy | Medium with real data | Client | Agree disclosure rules with the client before live use. | At pilot start |
| 10 | Browser behavior is checked by hand and by static script checks; there is no automated browser test. | Quality | Low | Engineering | Add automated browser checks when a browser tool is approved on both Macs. | No |
| 11 | Sessions live in server memory; a restart signs everyone out. | Availability | Low | Engineering | Acceptable locally; revisit with hosting. | No |
| 12 | A code change that alters findings without raising the engine version stops monitoring at backtest 2. | Availability | Low | Engineering | The stop is deliberate (integrity first); the message names the fix. | No |
| 13 | The keep-alive works only while this Mac is on and someone is signed in. | Availability | Low locally | Founder | Hosting decision after the pilot. | Later |
| 14 | Performance is measured up to ten times the fictional volume (57,960 events), not beyond. | Performance | Low | Engineering | Measure again with the pilot's real volume before choosing a platform. | No |
| 15 | Monitoring and verification are deterministic, but correctness rests on the written rules and the hand answers we chose. | Analytical | Low | Analyst | Analyst review of every finding before release; extend scenarios as clients raise cases. | No |

**Unverified assumptions:** the fictional deliveries resemble real exports; a weekly cutoff in Boston time suits the firm; five is an acceptable minimum group; the founders' Macs keep disk encryption on; no one copies `practice-logins.md` off the device; backups that include `accounts.sqlite` (password hashes only) stay on an encrypted drive.
