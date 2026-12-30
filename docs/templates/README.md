<!-- Generated from docs/templates/README.md by `python run.py report`. Edit the template, not this file. -->
# Bank Risk Monitor

A Streamlit app that scores U.S. banks on financial risk relative to banks of similar size, with a backtest against real bank failures. Built on public FDIC data: {{bank_quarters}} quarterly reports from {{banks}} insured banks, {{first_quarter}} to {{last_quarter}}.

{{live_links}}

## Key finding

**A twelve-ratio score did not clearly beat one simple ratio, equity divided by assets.**

When each method flags the riskiest 5% of banks and has four quarters to give a warning:

| Failures | Peer score caught | Equity / assets alone caught |
|---|---|---|
| 2007 to 2019, used to develop the method | {{dev_score_4q5_caught}} of {{dev_score_4q5_n}} ({{dev_score_4q5_share}}) | {{dev_eq_4q5_caught}} of {{dev_eq_4q5_n}} ({{dev_eq_4q5_share}}) |
| 2020 onward, tested once with the method locked | {{hold_score_4q5_caught}} of {{hold_score_4q5_n}} ({{hold_score_4q5_share}}) | {{hold_eq_4q5_caught}} of {{hold_eq_4q5_n}} ({{hold_eq_4q5_share}}) |
| 2020 onward, without the three large 2023 failures | {{ex_score_4q5_caught}} of {{ex_score_4q5_n}} | {{ex_eq_4q5_caught}} of {{ex_eq_4q5_n}} |

- **The recent edge comes from Silicon Valley Bank, Signature Bank and First Republic.** The ratios were chosen knowing what happened in 2023, so this is not a blind test. With {{hold_score_4q5_n}} failures the difference could also be chance (exact test, p = {{sign_p}}).
- **Most flags are false alarms.** Only {{hold_score_4q5_precision}} of the score's flags since 2020 were followed by a failure within four quarters: {{hold_score_4q5_false}} false alarms across {{hold_score_4q5_banks_flagged}} flagged banks.
- **Silicon Valley Bank was not in the riskiest 5% on its last report.** The score flagged it in {{svb_flagged5}} of the {{svb_n}} quarters before it failed, but not in the final two.
- **Why one ratio is hard to beat.** Low equity is a late sign: {{dev_under2}} of the banks that failed from 2007 to 2019 already had equity below two percent of assets on their last report. One quarter before failure the ratio flagged {{lead_dev_1_eq}} of {{lead_dev_1_n}} and the score {{lead_dev_1_score}}. Eight quarters before, the score was ahead, {{lead_dev_8_score}} to {{lead_dev_8_eq}}, though recent failures do not confirm that. [Full analysis](docs/RESULTS.md).
- **Median warning was {{hold_score_4q5_warning}} months** for the failures caught since 2020.

This is an educational screening tool using public data. It is not a failure prediction, an official rating or financial advice.

![Bank Lookup page](docs/screenshots/lookup.jpg)

![Backtest page](docs/screenshots/backtest.jpg)

## How it works

```mermaid
flowchart LR
    A[FDIC API] --> B[Raw files]
    B --> C[DuckDB SQL: ratios, peer ranks, scores]
    C --> D[Backtest in Python]
    C --> E[App data]
    D --> F[Saved results]
    E --> G[Streamlit app]
    F --> G
    F --> H[Numbers in these docs]
```

## Set-up

Needs Python 3.12. In PowerShell, from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py app
```

The app opens at http://localhost:8501. It reads a data file that is already in the repository, so no download is needed.

| Task | Command |
|---|---|
| Open the app | `.\.venv\Scripts\python.exe run.py app` |
| Download new FDIC data and rebuild the app's data | `.\.venv\Scripts\python.exe run.py refresh` |
| Rerun the backtest and update the numbers in the docs | `.\.venv\Scripts\python.exe run.py backtest` |
| Run the tests | `.\.venv\Scripts\python.exe -m pytest` |

The backtest needs the full database, so run `refresh` once first. It downloads about 90 quarters (several minutes) and resumes if interrupted. On macOS or Linux, use `.venv/bin/python` instead.

## Method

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
- {{verify_ok}} of {{verify_n}} figures match reports published by the FDIC and by federal inspectors general for {{verify_banks}} failed banks, including Silicon Valley Bank. Securities losses added up over all banks are within {{industry_max_diff}} of the FDIC's own total. The {{verify_miss}} exceptions are explained in [docs/VERIFICATION.md](docs/VERIFICATION.md).

## Limits

- **Few recent failures.** There were {{hold_score_4q5_n}} from 2020 to {{failures_through}}. The 95% interval for the score's catch rate is {{hold_score_4q5_ci}}.
- **Reports are slow.** A deposit run can end a bank in days. Quarterly data cannot see it coming.
- **Amended data.** The API holds the latest version of each report. Republic First Bank, for example, restated three quarters in September 2023, and only the restated figures are available here.
- **Relative scores.** In a bad year, a bank that looks typical may still be weak.
- **Missing fair values.** Savings institutions did not report securities fair values in this data before 2012, so {{rate_missing_before}} of reports before then have no interest rate category.
- **Mergers.** Troubled banks that were sold before failing count as false alarms.

## Project layout

| Path | Contents |
|---|---|
| `config.yaml` | Every setting, including ratios, weights and peer groups |
| `sql/` | Ratios, peer groups, percentiles, scores and flags in DuckDB SQL |
| `src/bankrisk/` | Download, build, backtest and report code |
| `app/` | The Streamlit app |
| `outputs/` | Saved results. Every figure in this README comes from here |
| `data/app/` | The small data files the app reads |
| `docs/index.html` | The results page hosted on GitHub Pages |
| `docs/` | [Results explained](docs/RESULTS.md), [decisions](docs/DECISIONS.md), [data dictionary](docs/data_dictionary.md), [verification](docs/VERIFICATION.md), [deployment](docs/DEPLOY.md), [final report](docs/FINAL_REPORT.md), [interview guide](docs/INTERVIEW_GUIDE.md) |

Data: [FDIC BankFind Suite API](https://api.fdic.gov/banks/docs/), downloaded {{downloaded}}. This project is not affiliated with or endorsed by the FDIC.
