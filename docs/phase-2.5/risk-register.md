# ThroughLine | Remaining-risk register

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional prototype · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

Risks that remain after Phase 2.5, highest priority first. **Priority** combines the harm to a buyer's decision with how likely it is once real data is involved. **Owner** is who decides the next step. Fixed defects are in the [integrity assessment](integrity-assessment.md#confirmed-defects-fixed-in-this-milestone).

| # | Risk | Type | Priority | Owner | What reduces it | Decision needed |
|---:|---|---|---|---|---|---|
| 1 | No independent professional security review or penetration test. | Security | High before pilot | Founder | Engage a reviewer before real data. | Yes: budget and timing |
| 2 | Encryption at rest and off-device backup are not in place; a lost or damaged Mac loses everything after the last copy. | Recovery | High before pilot | Founder | Approve the [proposed backup](pre-production-checklist.md#proposed-backup-for-founder-approval) and confirm disk encryption. | Yes |
| 3 | Slow declines over more than three months are missed. | Rule limitation | Medium | Founder, then client | Longer-window trend rule. | Yes: rule change |
| 4 | Seasonal patterns raise alerts that a year of history would explain. | Rule limitation | Medium | Founder, then client | Same-month-last-year comparison once 13 months exist. | Yes: rule change |
| 5 | One extreme baseline month can hide a later deterioration. | Rule limitation | Medium | Founder, then client | Robust baseline or an extreme-month flag. | Yes: rule change |
| 6 | Faster closures can mask growing open work; no rule watches open work. | Rule limitation | Medium | Founder, then client | Open-work rule beside closure medians. | Yes: rule change |
| 7 | Rule settings are teaching values never checked against a real client's history. | Data | Medium | Client with analyst | Choose settings with the client after reviewing its own history. | At pilot start |
| 8 | Tested on one ARM64 Mac only (Python 3.12.7 fully; 3.9.6 partly). | Portability | Medium | Richard and Lloyd | Run the [machine guide](../running-on-different-machines.md) checks on the second Mac. | No |
| 9 | Small counts such as one canceled request appear in groups of five or more. | Privacy | Medium with real data | Client | Agree disclosure rules with the client before live use. | At pilot start |
| 10 | Browser behavior is checked by hand and by static script checks; there is no automated browser test. | Quality | Low | Engineering | Add automated browser checks when a browser tool is approved on both Macs. | No |
| 11 | Sessions live in server memory; a restart signs everyone out. | Availability | Low | Engineering | Acceptable locally; revisit with hosting. | No |
| 12 | A code change that alters findings without raising the engine version stops monitoring at backtest 2. | Availability | Low | Engineering | The stop is deliberate (integrity first); the message names the fix. | No |
| 13 | The keep-alive works only while this Mac is on and someone is signed in. | Availability | Low locally | Founder | Hosting decision after the pilot. | Later |
| 14 | Performance is measured up to ten times the fictional volume (57,960 events), not beyond. | Performance | Low | Engineering | Measure again with the pilot's real volume before choosing a platform. | No |
| 15 | Monitoring and verification are deterministic, but correctness rests on the written rules and the hand answers we chose. | Analytical | Low | Analyst | Analyst review of every finding before release; extend scenarios as clients raise cases. | No |

**Unverified assumptions:** the fictional deliveries resemble real exports; a weekly cutoff in Boston time suits the firm; five is an acceptable minimum group; the founders' Macs keep disk encryption on; no one copies `practice-logins.md` or `accounts.sqlite` off the device.
