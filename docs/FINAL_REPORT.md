<!-- Generated from docs/templates/FINAL_REPORT.md by `python run.py report`. Edit the template, not this file. -->
# Final report

All results use real FDIC data (Q1 2005 to Q3 2026, downloaded 2026-12-24). No synthetic data was used outside the unit tests.

## Key results

Riskiest 5% of banks flagged, four-quarter warning window:

| | Peer score | Equity / assets alone |
|---|---|---|
| Failures caught, 2007 to 2019 (development) | 472 of 535 (88%) | 498 of 535 (93%) |
| Failures caught, 2020 onward (holdout) | 15 of 20 (75%) | 12 of 20 (60%) |
| Same, without the three 2023 case studies | 12 of 17 | 12 of 17 |
| Holdout flags followed by a failure | 0.6% | 0.4% |
| Holdout false alarms (bank-quarters) | 5,644 | 5,652 |
| Holdout median warning | 10.2 months | 10.9 months |

**What this supports.** The score is a reasonable way to see where a bank stands against its peers. There is no solid evidence that it finds failures better than equity / assets. It was worse on development data, and its holdout edge (4 failures only it caught against 1 only the ratio caught, p = 0.38) rests on the three 2023 failures that informed the choice of ratios.

**Why.** Low equity is a late sign, and 44% of the banks that failed from 2007 to 2019 already had equity below two percent of assets on their last report. The ratio's lead comes from the last three quarters before failure. Eight quarters before, the score flagged more (144 against 110 of 535), but recent failures do not confirm this. This was looked at after the holdout and is explained in [RESULTS.md](RESULTS.md).

### Case studies

| Bank | Quarters in riskiest 5%, score | Same, equity / assets | Score's rank on last public report |
|---|---|---|---|
| Silicon Valley Bank (failed 2023-03-10) | 4 of 8 | 4 of 8 | Riskier than 85% of banks; in riskiest 5%: no |
| Signature Bank (failed 2023-03-12) | 7 of 8 | 3 of 8 | Riskier than 97% of banks; in riskiest 5%: yes |
| First Republic (failed 2023-05-01) | 2 of 8 | 0 of 8 | Riskier than 95% of banks; in riskiest 5%: yes |

All three failure dates match the FDIC failures data.

### Misses

At these settings the score missed 5 of 20 holdout failures: Heartland Tri-State Bank (2023), First NB of Lindsay (2024), Pulaski Savings Bank (2025), Tioga-Franklin Savings Bank (2026), United Fidelity Bank FSB (2026).

## What works

- **Data:** full history with paging, retries, resumable downloads and checks against the record count the API reports.
- **Scoring:** ratios, peer groups and scores in SQL. 99.8% of bank-quarters have a score.
- **Backtest:** the method was committed and locked before the holdout ran. No method change followed. Later runs with the same data gave the same results.
- **App:** five pages, tested on active, failed, merged, renamed and unknown banks, and on phone width.
- **Verification:** 40 of 44 figures match published reports for 4 failed banks, and industry totals are within 0.8% ([details](VERIFICATION.md)).

## What does not work, or is weak

- **The score does not clearly beat the baseline.** This is the main result, not a footnote.
- **Precision is very low.** At the 5% setting, 1,346 different banks were flagged in the holdout to catch 15 failures.
- **The logistic model did not earn a place.** On the holdout it caught 12 of 20 at four quarters and 11 of 20 at eight.
- **The holdout is not fully blind,** because the ratios were chosen knowing about 2023.
- **Amended figures** cannot be separated from original ones in this data source.
- **Not deployed.** Nothing was pushed or published. [DEPLOY.md](DEPLOY.md) has the steps, and the GitHub Actions workflow has not run on GitHub yet.

## Decisions to review

1. **D-019, the rule for adopting the logistic model.** My first rule compared it only with the main score, and it passed. I added the same test against equity / assets after seeing development results, and it failed. This was before the holdout and makes adoption harder, but it is a rule changed after seeing data.
2. **D-021, keeping equal weights** although the baseline did better on development data. Re-weighting toward capital would have improved development results and might only have fitted the 2008 crisis.
3. **D-020, growth in both directions.** Chosen on development data (55% against 40% average recall). It is the only part of the score that was selected by results.
4. **D-009, commercial real estate includes owner-occupied property,** so it reads higher than the supervisory ratio.
5. **D-001 and D-002:** the project sits in its own subfolder and repository, with a no-reply commit email.

The full list is in [DECISIONS.md](DECISIONS.md).

## Resume bullets

- Built a bank risk screening app in Python, DuckDB SQL and Streamlit that ranks U.S. banks against similar-sized peers on 12 financial ratios, using 556,280 FDIC quarterly reports from 9,687 banks (2005 to 2026)
- Backtested the score on 555 bank failures with look-ahead controls and a locked 2020-onward holdout; it caught 15 of 20 recent failures by flagging 5% of banks, against 12 for a one-ratio baseline that did better on 2007 to 2019 failures
