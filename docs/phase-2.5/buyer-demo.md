# ThroughLine | Buyer-facing fictional demonstration

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional demonstration script, not a sales claim · **Authority:** [Phase 2.5 decision](../../business/decision-log.md#2026-12-21--phase-25-buyer-trust-and-data-integrity)

**Fictional.** Every firm, property, person and figure is invented. Use this script to show a small-business owner how ThroughLine turns records into a decision they can check. Do not present it as a client result, a standard price or a promise of improvement.

**The buyer's question:** "Our repair visits feel slower. Is that real, how sure are you, and what should I look at?"

## Before the meeting (5 minutes)

1. Run the [Phase 2.5 checklist](README.md) section 1, so all three cutoffs and monitoring are verified.
2. Sign in as `org1.admin` and open **Alerts**. Confirm the heading says monitoring last checked the verified Oct 5 cutoff and no "Outdated" notice shows.

## The demonstration (15 minutes)

| Step | Show | Say |
|---|---|---|
| 1 | **Alerts** summary cards | "Six things need a person; 31 checks need nothing. Quiet checks are recorded too, so silence is evidence." |
| 2 | Open **Sustained increase in first-visit wait** (R01) and read **In plain language** | "Question 1 is what we observed. Question 2 is why the rule flagged it. Question 3 says how complete the records were." |
| 3 | The three figures: 37.93 h now against 16.52 to 20.03 h before | "Every one of the last four weeks is slower than every one of the four before. Still open: 32 of 75 recent requests against 22 of 67 before." |
| 4 | **Verify this finding** | "You don't have to trust us. Here is each week, how many requests were timed, which rank is the median and the rule version. Nothing here shows a tenant or an employee." |
| 5 | **Possible explanations** | "These are hypotheses to test with your coordinator, not findings. The data shows the change, not its cause." |
| 6 | Question 7 | "Whether to act and what to change is your decision. We don't rank your staff." |
| 7 | Question 8 | "After a change, we watch request-to-closure and open repairs at the next cutoff. A better number later still won't prove the change caused it." |
| 8 | R02's held comparison and July rent collection | "Where records are missing we say so. July collection is unknown, not zero." |
| 9 | **Open routine repairs** check for R01 | "Faster closures can hide a growing backlog, so a separate rule watches open work. Here the open counts overlap, so nothing is flagged." |
| 10 | A01's withheld result | "With fewer than five requests we hold the comparison so nobody can be singled out." |
| 11 | Resolve note in **Manage this alert** | "Closing an alert records that the review is done. It doesn't show the outcome improved." |

## Showing a failure honestly (optional, 3 minutes)

Use the [recovery exercise](recovery-exercise.md) or the saved screenshot of [a held verification](verify-held.png). Say: "If a saved report no longer matches its source history, the finding is held and monitoring refuses to run until it is fixed. We would rather show nothing than show something wrong."

## What not to say

- No confidence percentages, scores or "AI found". The rules are fixed, written and checkable.
- No "this will save you X hours" or return on investment. Those need the client's own before-and-after measures.
- No suggestion that the fictional rule settings are targets or industry benchmarks.
