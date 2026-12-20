# Small healthcare organizations | Market research and sources

**Version:** 0.2 · **Revision date:** December 19, 2026 · **Status:** Deferred healthcare research

**Research date: December 17, 2026.** This research covers the [deferred healthcare application](overview.md) of ThroughLine’s [consulting service](product-overview.md). It estimates how many health centers and physician offices meet two working definitions of “small.” These figures do not describe the [property management market](brief.md#who-we-serve).

## 1. Community health centers: count organizations, not locations

We counted organizations in the [2025 federal Health Center Program awardee workbook (XLSX, 28 MB)](https://data.hrsa.gov/DataDownload/StaticDocuments/H80-2025.xlsx). The initial screen is **up to 10,000 patients in a year**, a ThroughLine research choice rather than a government definition. A second cutoff shows how the pool changes if the first proves too narrow.

| Reporting geography | All awardees | Up to 10,000 patients | 10,001–25,000 | Over 25,000 |
|---|---:|---:|---:|---:|
| National, including territories | 1,356 | 464 | 496 | 396 |
| New England | 99 | 28 | 42 | 29 |
| Massachusetts | 37 | 6 | 15 | 16 |
| Connecticut | 16 | 2 | 9 | 5 |
| Maine | 18 | 12 | 3 | 3 |
| New Hampshire | 9 | 4 | 5 | 0 |
| Rhode Island | 8 | 0 | 6 | 2 |
| Vermont | 11 | 4 | 4 | 3 |

**Interpretation.** A Massachusetts-only search yields six organizations at the proposed size limit. If introductions are scarce, expanding to New England keeps the same size criterion and yields 28. Alternatively, raising the Massachusetts threshold to 25,000 yields 21 organizations. Interviewing a clinic manager will establish whether one team has authority to run a test, even at a larger organization.

**How to reproduce.** Match `HealthCenterInfo` to `Table3A` on `BHCMISID`, one record per organization. Sum the two line 39 totals (`T3a_L39_Ca` + `T3a_L39_Cb`) for each row. Group by `HealthCenterState` and the mutually exclusive patient bands above. Count each organization once. New England is the sum of the six state rows; do not add overlapping geographies. This count excludes program look-alikes and other providers outside the awardee file.

**Cross-checks.** All 1,356 organizations matched and had numeric line 39 totals. The sums agree with the published [national summary](https://data.hrsa.gov/topics/healthcenters/uds/overview/national) (32,746,392 patients) and [Massachusetts summary](https://data.hrsa.gov/topics/healthcenters/uds/overview/state/ma) (884,863 patients). The figures describe 2025; the summary pages update annually.

## 2. Physician offices: a separate outreach pool

The [2022 Statistics of U.S. Businesses](https://www.census.gov/data/datasets/2022/econ/susb/2022-susb.html) counts employer firms by enterprise employment size. We used **fewer than 20 employees** to approximate a small organization. This includes staff beyond physicians and does not establish ownership, specialty or independent purchasing authority.

| Geography | Under 5 employees | 5–9 | 10–19 | Under 20 combined | All sizes |
|---|---:|---:|---:|---:|---:|
| United States | 88,250 | 25,461 | 15,554 | 129,265 | 145,305 |
| Massachusetts | 1,018 | 405 | 266 | 1,689 | 2,072 |

**How to reproduce.** In the [Census U.S. and states data file (CSV format, 55 MB)](https://www2.census.gov/programs-surveys/susb/tables/2022/us_state_6digitnaics_2022.txt), filter `NAICS` to `6211` (Offices of Physicians) and `STATE` to `00` or `25`. Use `FIRM`, not the establishment count. The three size bands sum to the published `<20` subtotal (`ENTRSIZE` = `33`). This category covers multiple specialties.

For a different perspective, the [2024 physician practice survey](https://www.ama-assn.org/practice-management/private-practices/smaller-share-doctors-private-practice-ever) found that 47.4% of surveyed U.S. physicians, on a weighted basis, worked in practices with ten or fewer physicians. This is a share of physicians, not a count of businesses. Do not multiply it by the firm counts.

**Market-sizing limit.** The two datasets use different years, populations and definitions of size. Keep them separate. A revenue estimate needs evidence of fit, a sustainable annual fee and realistic delivery capacity. The [deferred health center proposal](pricing.md#deferred-healthcare-terms) could help estimate delivery costs if revisited. Participation at no charge would not establish willingness to pay.

## 3. Evidence for the pilot design

| Resource | How to use it |
|---|---|
| [National Health Statistics Report 207, published 2024 (PDF)](https://www.cdc.gov/nchs/data/nhsr/nhsr207.pdf) | In 2022, 10.6% of U.S. adults reported delaying or going without medical care in the prior 12 months because an appointment was unavailable when needed. This concerns **getting an appointment**, not time spent waiting at the clinic. It cannot estimate a particular center’s delays. |
| [Model for Improvement](https://www.ihi.org/library/model-for-improvement) | Agree on a specific aim and test one change on a small scale before expanding it. |
| [Establishing measures](https://www.ihi.org/library/model-for-improvement/establishing-measures) | Track the outcome for patients, whether the team used the new process and any unintended effects. Use small samples when routine data collection would overburden staff. |

## 4. What to verify before offering a subscription

Healthcare is outside the [current interview round](brief.md#current-discovery-interviews). If healthcare discovery resumes, adapt the [core interview questions](../discovery/interview-guide.md) to the clinic setting. Ask the person who can approve spending and someone who handles the workflow which event times are reliable, whether weekly review would change a decision, how much staff time it takes and what budget could cover a recurring service. Track those answers separately from the public counts.

**Contact:** Richard Casimir and Lloyd Walter · throughlineusa@gmail.com
