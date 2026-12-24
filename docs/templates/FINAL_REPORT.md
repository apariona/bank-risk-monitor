<!-- Generated from docs/templates/FINAL_REPORT.md by `python run.py report`. Edit the template, not this file. -->
# Final report

All results use real FDIC data ({{first_quarter}} to {{last_quarter}}, downloaded {{downloaded}}). No synthetic data was used outside the unit tests.

## Key results

Riskiest 5% of banks flagged, four-quarter warning window:

| | Peer score | Equity / assets alone |
|---|---|---|
| Failures caught, 2007 to 2019 (development) | {{dev_score_4q5_caught}} of {{dev_score_4q5_n}} ({{dev_score_4q5_share}}) | {{dev_eq_4q5_caught}} of {{dev_eq_4q5_n}} ({{dev_eq_4q5_share}}) |
| Failures caught, 2020 onward (holdout) | {{hold_score_4q5_caught}} of {{hold_score_4q5_n}} ({{hold_score_4q5_share}}) | {{hold_eq_4q5_caught}} of {{hold_eq_4q5_n}} ({{hold_eq_4q5_share}}) |
| Same, without the three 2023 case studies | {{ex_score_4q5_caught}} of {{ex_score_4q5_n}} | {{ex_eq_4q5_caught}} of {{ex_eq_4q5_n}} |
| Holdout flags followed by a failure | {{hold_score_4q5_precision}} | {{hold_eq_4q5_precision}} |
| Holdout false alarms (bank-quarters) | {{hold_score_4q5_false}} | {{hold_eq_4q5_false}} |
| Holdout median warning | {{hold_score_4q5_warning}} months | {{hold_eq_4q5_warning}} months |

**What this supports.** The score is a reasonable way to see where a bank stands against its peers. There is no solid evidence that it finds failures better than equity / assets. It was worse on development data, and its holdout edge ({{score_only}} failures only it caught against {{eq_only}} only the ratio caught, p = {{sign_p}}) rests on the three 2023 failures that informed the choice of ratios.

**Why.** Low equity is a late sign, and {{dev_under2}} of the banks that failed from 2007 to 2019 already had equity below two percent of assets on their last report. The ratio's lead comes from the last three quarters before failure. Eight quarters before, the score flagged more ({{lead_dev_8_score}} against {{lead_dev_8_eq}} of {{lead_dev_8_n}}), but recent failures do not confirm this. This was looked at after the holdout and is explained in [RESULTS.md](RESULTS.md).

### Case studies

| Bank | Quarters in riskiest 5%, score | Same, equity / assets | Score's rank on last public report |
|---|---|---|---|
| Silicon Valley Bank (failed 2023-03-10) | {{svb_flagged5}} of {{svb_n}} | {{svb_eq_flagged5}} of {{svb_eq_n}} | Riskier than {{svb_last}} of banks; in riskiest 5%: {{svb_last_flag}} |
| Signature Bank (failed 2023-03-12) | {{sbny_flagged5}} of {{sbny_n}} | {{sbny_eq_flagged5}} of {{sbny_eq_n}} | Riskier than {{sbny_last}} of banks; in riskiest 5%: {{sbny_last_flag}} |
| First Republic (failed 2023-05-01) | {{frb_flagged5}} of {{frb_n}} | {{frb_eq_flagged5}} of {{frb_eq_n}} | Riskier than {{frb_last}} of banks; in riskiest 5%: {{frb_last_flag}} |

All three failure dates match the FDIC failures data.

### Misses

At these settings the score missed {{missed_n}} of {{hold_score_4q5_n}} holdout failures: {{missed_list}}.

## What works

- **Data:** full history with paging, retries, resumable downloads and checks against the record count the API reports.
- **Scoring:** ratios, peer groups and scores in SQL. {{scored}} of bank-quarters have a score.
- **Backtest:** the method was committed and locked before the holdout ran. No method change followed. Later runs with the same data gave the same results.
- **App:** five pages, tested on active, failed, merged, renamed and unknown banks, and on phone width.
- **Verification:** {{verify_ok}} of {{verify_n}} figures match published reports for {{verify_banks}} failed banks, and industry totals are within {{industry_max_diff}} ([details](VERIFICATION.md)).

## What does not work, or is weak

- **The score does not clearly beat the baseline.** This is the main result, not a footnote.
- **Precision is very low.** At the 5% setting, {{hold_score_4q5_banks_flagged}} different banks were flagged in the holdout to catch {{hold_score_4q5_caught}} failures.
- **The logistic model did not earn a place.** On the holdout it caught {{hold_logit_4q5_caught}} of {{hold_logit_4q5_n}} at four quarters and {{hold_logit_8q5_caught}} of {{hold_logit_8q5_n}} at eight.
- **The holdout is not fully blind,** because the ratios were chosen knowing about 2023.
- **Amended figures** cannot be separated from original ones in this data source.
- **Not deployed.** Nothing was pushed or published. [DEPLOY.md](DEPLOY.md) has the steps, and the GitHub Actions workflow has not run on GitHub yet.

## Decisions to review

1. **D-019, the rule for adopting the logistic model.** My first rule compared it only with the main score, and it passed. I added the same test against equity / assets after seeing development results, and it failed. This was before the holdout and makes adoption harder, but it is a rule changed after seeing data.
2. **D-021, keeping equal weights** although the baseline did better on development data. Re-weighting toward capital would have improved development results and might only have fitted the 2008 crisis.
3. **D-020, growth in both directions.** Chosen on development data ({{growth_two}} against {{growth_high}} average recall). It is the only part of the score that was selected by results.
4. **D-009, commercial real estate includes owner-occupied property,** so it reads higher than the supervisory ratio.
5. **D-001 and D-002:** the project sits in its own subfolder and repository, with a no-reply commit email.

The full list is in [DECISIONS.md](DECISIONS.md).

## Resume bullets

- Built a bank risk screening app in Python, DuckDB SQL and Streamlit that ranks U.S. banks against similar-sized peers on 12 financial ratios, using {{bank_quarters}} FDIC quarterly reports from {{banks}} banks ({{first_year}} to {{last_year}})
- Backtested the score on {{total_failures}} bank failures with look-ahead controls and a locked 2020-onward holdout; it caught {{hold_score_4q5_caught}} of {{hold_score_4q5_n}} recent failures by flagging 5% of banks, against {{hold_eq_4q5_caught}} for a one-ratio baseline that did better on 2007 to 2019 failures
