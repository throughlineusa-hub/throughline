# ThroughLine | 5-minute demo walkthrough

**Version:** 1.0 · **Revision date:** December 21, 2026 · **Status:** Fictional demonstration · **Authority:** [Phase 4.5 decision](../../business/decision-log.md#2026-12-21--phase-45-reusable-engagement-analysis)

**For:** the operating lead of a small consulting firm. **Goal:** find out whether this would help with a real engagement, not to sell it. Everything on screen is fictional. Say so first.

## Before the meeting

1. Run `python3 -m throughline keepalive status` and confirm the workspace is up. If the demo is missing, follow [Set it up](README.md#set-it-up).
2. Sign in at `http://127.0.0.1:8765` as `advisory.partner` and choose your own password. Do this ahead of time so no temporary password appears on screen.
3. Open **Engagements → Fictional Services Co.** and leave it on **Overview**. Close other tabs and the operator view.

## The five minutes

| Time | Show | Say |
|---|---|---|
| 0:00 | **Overview** | "This fictional firm sold a review, and the buyer expects a pricing model. Today we’ll check one question: does the work still pay after outside help? We won’t forecast new prices. What would you expect the client to receive?" |
| 0:15 | **Packages** | "Three fictional packages, side by side. The client can see what each one leaves out before choosing. These are our guess. How do yours differ?" |
| 0:30 | **Engagements → Fictional Services Co. → Scope and goals** | "This is the page both sides signed: four deliverables, and pricing is not one of them. Halfway through, someone asked what to charge next quarter. It was marked extra, and the client chose to keep the review as agreed." |
| 0:50 | Back to **Overview**: the **Definitions differ** note and **Datasets and findings** | "Two exports came in: the P&L and the job list. They must agree for every month or we use neither. We also caught that this client leaves subcontractors out of its gross margin." |
| 1:15 | **Reports and briefing** → in **Report history**, the row with cutoff 2026-07-01, press **v1** → **One-page briefing** | "This is what the client reads. The decision is at the top. Revenue rose from $60,000 to $93,000 a month while gross margin fell from 45.42% to 33.39%. By the client's own definition, margin looked like it was rising." |
| 2:15 | The two service-line charts | "Project work grew from a quarter to almost half of revenue. Its margin went from 30% to 15%. Were extras included in the fee? We would need agreed scope and change records to check. This chart alone can’t answer that." |
| 2:45 | The recommendation in the briefing | "One recommendation, reviewed by a second person. It names who decides at the client, what we expect, when we will check and what we are unsure about. Writing it down is meant to keep expectations the same on both sides." |
| 3:30 | **Outcome check** | "Before, 33.39%. We expected at least 38% by September. The actual figure was 39.66%, so the expected result was met. The client's own target was 40%, so that was not met. We show both, and we do not claim our advice caused it." |
| 4:15 | **Methods** | "The definitions and steps are saved without any client data. We used the same method for a second invented client with different spreadsheets, and it correctly said no action was needed." |
| 4:40 | Stop sharing the screen | Ask the questions below. |

## Ask, then listen

Show the [fictional scope card](../../discovery/scope-card.md) separately from the software. Ask the buyer to explain what is included. Ask which preparation step this replaces, how often it recurs and what would still require their time. If a folder is working fine, leave it alone. Keep the client relationship with the firm. No real files or credentials.

1. Think of your last finished engagement. Could you have filled in that outcome screen? What was missing?
2. When did a client last expect more than their package covered? What had been written down?
3. Which part of this would you not trust, and what would you check?
4. What would have to be true for you to try it on one engagement?

Keep answers in approved storage outside this project, without names or client details. Bring back only coded themes.

## If they ask

| Question | Honest answer |
|---|---|
| Does it connect to OneDrive? | No. Use the [readiness checklist](../../business/engagement-kit.md#readiness--export-checklist) to rehearse with fictional summaries. The practice importer uses prepared fixtures only. |
| Is this AI? | No. Fixed calculations, checked against answers worked by hand. A person writes each recommendation. |
| How much time will it save? | We do not know. We have measured the computer's time, not yours. A trial would measure both. |
| Can my consultants see each other's clients? | Only engagements they are assigned. Access ends when the engagement does. |
| What if a report is wrong? | The old version stays, a new one replaces it with the reason, and the report shows the client has not been informed until a person records it. |
| Does it track package scope? | In this fictional demo, yes: what was bought, delivered, left and extra. A person decides what is extra. It sets no price and sends nothing. What would you change? |
| Can it tell me what extra work costs? | In hours, for each request and for the firm. Never by person. It does not turn hours into money. |
| Could an AI agent do this? | Nothing here uses AI. Which step would you hand over first, and what would you need to check? |
| Can it read our Word files and PDFs? | Not today. It reads Excel and CSV files whose layout has been set up. We have a plan for the others and want to know which ones hold your figures. |
| Can we use it with real client data? | Not yet. This is a fictional prototype on one computer. |

## If something goes wrong

- **Page will not load:** run `python3 -m throughline keepalive status`; it restarts within about 30 seconds.
- **No engagements listed:** you are signed in as a consultant whose engagement is finished. Sign in as `advisory.partner`.
- **Otherwise:** use a printed copy of the briefing.
