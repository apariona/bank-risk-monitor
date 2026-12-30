<!-- Generated from docs/templates/METHOD.md by `python run.py report`. Edit the template, not this file. -->
# Method, full results and limits

1. **Group** banks by total assets each quarter, so a bank is compared with others its size.
2. **Rank** each bank within its group on twelve ratios, from 0 (least risky) to 100 (riskiest).
3. **Average** the ranks into five categories, then average the categories into a score from 0 to 100.

| Category (20% each) | Ratios |
|---|---|
| Capital | Equity / assets; tier 1 leverage ratio |
| Liquidity | Uninsured deposits / deposits; cash and securities / assets; loans / deposits |
| Interest rate risk | Unrealized securities losses / equity, counting each loss once |
| Credit | Noncurrent loans; net charge-offs; commercial real estate / capital |
| Earnings and growth | Return on assets; one-year asset growth; one-year deposit growth |

**Backtest rules**

- A report counts as public {{lag}} days after quarter-end. Rankings use only what was public on that date.
- The method was developed on failures through 2019, locked with a hash, and committed. Only then was it run on failures from 2020. The commit history shows the order. Later analysis of why the results came out this way is labelled as such and changed nothing.
- A failure is caught if the bank was flagged at least once in the 4 or 8 quarters before it failed.
- A logistic regression on the same ratios was tried and not adopted. It beat the score on development data but not equity / assets alone.

### Results since 2020 (holdout)

{{hold_table}}

### Results from 2007 to 2019 (development)

{{dev_table}}

"Failing bank-quarters flagged" is stricter than "failures caught": it counts every quarter of the warning window, not just one. A false alarm is one flagged bank in one quarter, so a bank can count many times.

## Checks

- Tests cover ratio arithmetic, units, joins, missing data, look-ahead and every app page. All twelve ratios are also recalculated in pandas, separately from the SQL.
- {{verify_ok}} of {{verify_n}} figures match reports published by the FDIC and by federal inspectors general for {{verify_banks}} failed banks, including Silicon Valley Bank. Securities losses added up over all banks are within {{industry_max_diff}} of the FDIC's own total. The {{verify_miss}} exceptions are explained in [docs/VERIFICATION.md](VERIFICATION.md).

## Limits

- **Few recent failures.** There were {{hold_score_4q5_n}} from 2020 to {{failures_through}}. The 95% interval for the score's catch rate is {{hold_score_4q5_ci}}.
- **Reports are slow.** A deposit run can end a bank in days. Quarterly data cannot see it coming.
- **Amended data.** The API holds the latest version of each report. Republic First Bank, for example, restated three quarters in September 2023, and only the restated figures are available here.
- **Relative scores.** In a bad year, a bank that looks typical may still be weak.
- **Missing fair values.** Savings institutions did not report securities fair values in this data before 2012, so {{rate_missing_before}} of reports before then have no interest rate category.
- **Mergers.** Troubled banks that were sold before failing count as false alarms.
