# Services configuration: hand-worked answers (Fictional)

**Status:** Fictional exercise answers for Phase 4.5 · **Revised:** December 21, 2026

These answers were worked by hand from the generator's settings in `throughline/services_sample.py`: revenue by service line, plus staff and subcontractor cost as whole percentages of each line's revenue. They are typed into `services.HAND`, not computed by the code they check, so `python3 -m throughline.validation` and the first backtest can show when the code drifts. Both clients and every figure are fictional.

## Definitions used

- **Revenue:** the P&L revenue accounts for the month. The job list's invoices must add up to the same figure for each service line.
- **Direct cost:** staff time on client work plus subcontractors. Rent and software are overhead, not direct cost.
- **Gross margin:** (revenue − direct cost) ÷ revenue × 100, rounded to two decimals.
- **The client's own gross margin:** the client's reported gross profit ÷ revenue × 100. Fictional Services Co. books subcontractors *below* gross profit, so its own figure subtracts staff time only.

## Fictional Services Co. (SVC-NORTH), engagement ENG-101

| Month | Revenue | Staff time | Subcontractors | Gross margin | Client's own gross margin |
|---|---:|---:|---:|---:|---:|
| Jan 2026 | $60,000 | $28,250 | $4,500 | 27,250 ÷ 60,000 = **45.42%** | 31,750 ÷ 60,000 = 52.92% |
| Mar 2026 | $73,000 | $33,600 | $9,360 | 30,040 ÷ 73,000 = **41.15%** | 53.97% |
| Jun 2026 | $93,000 | $41,700 | $20,250 | 31,050 ÷ 93,000 = **33.39%** | 51,300 ÷ 93,000 = **55.16%** |
| Jul 2026 | $92,000 | $41,300 | $16,720 | 33,980 ÷ 92,000 = **36.93%** | 55.11% |
| Sep 2026 | $95,000 | $42,600 | $14,720 | 37,680 ÷ 95,000 = **39.66%** | 55.16% |

Staff time in January: retainer 50% of $40,000, project work 40% of $15,000, training 45% of $5,000 = $20,000 + $6,000 + $2,250 = $28,250. Subcontractors: project work 30% of $15,000 = $4,500.

**What this shows (Fictional):** revenue rose by 55% from January to June while gross margin fell by 12.03 points. The client's own definition hides the fall: because it leaves subcontractors out, its gross margin *rose* from 52.92% to 55.16%. This is the definitions difference the report must show beside the standard measure.

**Where the change is concentrated (from the job list):**

| Service line | January margin | January share of revenue | June margin | June share of revenue |
|---|---:|---:|---:|---:|
| Project work | 100 − 40 − 30 = **30%** | 15,000 ÷ 60,000 = **25%** | 100 − 40 − 45 = **15%** | 45,000 ÷ 93,000 = **48.39%** |
| Retainer support | 50% | 66.67% | 50% | 45.16% |
| Training | 55% | 8.33% | 55% | 6.45% |

Project work grew from a quarter to almost half of revenue while its own margin halved as subcontractor cost rose from 30% to 45% of its revenue. This locates the change; it does not explain why subcontractor cost rose.

### Expected check result at each delivery

The setting was [approved by the founder](../../business/decision-log.md#2026-12-21--phase-45-policy-answers) on December 21, 2026: a fall beyond the previous three months by more than 2 points, or three falls in a row totalling 2 points or more.

| Cutoff | Months | Result | Why |
|---|---:|---|---|
| April 1, 2026 | 3 | **Not enough history** (`missing`) | The check needs three baseline months plus the latest month. |
| July 1, 2026 | 6 | **Attention required** (`problem`) | June 33.39% is 2.82 points below the lowest of March to May (36.21%), more than the 2-point setting. |
| August 1, 2026 | 7 | **No action** (`no_action`) | July 36.93% sits inside April to June (33.39% to 38.01%). |
| October 1, 2026 | 9 | **No action** (`no_action`) | September 39.66% is 0.83 points above the highest of June to August (38.83%), which is the favorable side, so there is no adverse breach. |

### Outcome check (the pilot demo)

The fictional recommendation REC-0001, recorded at the July 1 cutoff, expected gross margin **of at least 38% by September 2026**, labelled a hypothesis. The actual September figure is **39.66%**: expected result met. The client's stated target of 40% is **not met** (39.66 < 40). A before-and-after comparison cannot show that the recommendation caused the change.

## Fictional Studio LLC (SVC-SOUTH), engagement ENG-201

| Month | Revenue | Staff time | Freelancers | Gross margin |
|---|---:|---:|---:|---:|
| Jan 2026 | $28,000 | 42% of $20,000 + 35% of $8,000 = $11,200 | 10% of $20,000 = $2,000 | 14,800 ÷ 28,000 = **52.86%** |
| Jun 2026 | $32,000 | 42% of $23,000 + 35% of $9,000 = $12,810 | $2,300 | 16,890 ÷ 32,000 = **52.78%** |

The client's own gross margin subtracts both, so the two definitions agree. At the July 1 cutoff the check shows **No action**: a deliberate case where revenue grows and nothing needs attention.
