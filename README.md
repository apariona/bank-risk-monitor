<!-- Generated from docs/templates/README.md by `python run.py report`. Edit the template, not this file. -->
# Bank Risk Monitor

A Streamlit app that scores U.S. banks on financial risk relative to banks of similar size, with a backtest against real bank failures. Built on public FDIC data: 556,280 quarterly reports from 9,687 insured banks, Q1 2005 to Q3 2026.

**[See the results page](https://apariona.github.io/bank-risk-monitor/)**

## Key finding

**A twelve-ratio score did not clearly beat one simple ratio, equity divided by assets.**

When each method flags the riskiest 5% of banks and has four quarters to give a warning:

| Failures | Peer score caught | Equity / assets alone caught |
|---|---|---|
| 2007 to 2019, used to develop the method | 472 of 535 (88%) | 498 of 535 (93%) |
| 2020 onward, tested once with the method locked | 15 of 20 (75%) | 12 of 20 (60%) |
| 2020 onward, without the three large 2023 failures | 12 of 17 | 12 of 17 |

- **The recent edge comes from Silicon Valley Bank, Signature Bank and First Republic.** The ratios were chosen knowing what happened in 2023, so this is not a blind test. With 20 failures the difference could also be chance (exact test, p = 0.38).
- **Most flags are false alarms.** Only 0.6% of the score's flags since 2020 were followed by a failure within four quarters: 5,644 false alarms across 1,346 flagged banks.
- **Silicon Valley Bank was not in the riskiest 5% on its last report.** The score flagged it in 4 of the 8 quarters before it failed, but not in the final two.
- **Why one ratio is hard to beat.** Low equity is a late sign: 44% of the banks that failed from 2007 to 2019 already had equity below two percent of assets on their last report. One quarter before failure the ratio flagged 496 of 535 and the score 396. Eight quarters before, the score was ahead, 144 to 110, though recent failures do not confirm that. [Full analysis](docs/RESULTS.md).
- **Median warning was 10.2 months** for the failures caught since 2020.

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

- A report counts as public 60 days after quarter-end. Rankings use only what was public on that date.
- The method was developed on failures through 2019, locked with a hash, and committed. Only then was it run on failures from 2020. The commit history shows the order. Later analysis of why the results came out this way is labelled as such and changed nothing.
- A failure is caught if the bank was flagged at least once in the 4 or 8 quarters before it failed.
- A logistic regression on the same ratios was tried and not adopted. It beat the score on development data but not equity / assets alone.

### Results since 2020 (holdout)

| Horizon | Flagged | Method | Failures caught | Failing bank-quarters flagged | Flags followed by failure | False alarms | Median warning |
|---|---|---|---|---|---|---|---|
| 4 quarters | 5% | Equity / assets only | 12 of 20 (60%) | 43% | 0.4% | 5,652 | 10.9 months |
| 4 quarters | 5% | Logistic regression | 12 of 20 (60%) | 45% | 0.5% | 5,651 | 10.9 months |
| 4 quarters | 5% | Peer score | 15 of 20 (75%) | 57% | 0.6% | 5,644 | 10.2 months |
| 4 quarters | 10% | Equity / assets only | 16 of 20 (80%) | 53% | 0.3% | 11,312 | 10.4 months |
| 4 quarters | 10% | Logistic regression | 12 of 20 (60%) | 45% | 0.2% | 11,317 | 10.9 months |
| 4 quarters | 10% | Peer score | 16 of 20 (80%) | 64% | 0.3% | 11,306 | 10.6 months |
| 8 quarters | 5% | Equity / assets only | 14 of 20 (70%) | 34% | 0.6% | 4,763 | 17.7 months |
| 8 quarters | 5% | Logistic regression | 11 of 20 (55%) | 25% | 0.5% | 4,771 | 22.6 months |
| 8 quarters | 5% | Peer score | 15 of 20 (75%) | 43% | 0.8% | 4,754 | 17.1 months |
| 8 quarters | 10% | Equity / assets only | 16 of 20 (80%) | 45% | 0.4% | 9,539 | 21.0 months |
| 8 quarters | 10% | Logistic regression | 13 of 20 (65%) | 27% | 0.3% | 9,555 | 22.6 months |
| 8 quarters | 10% | Peer score | 16 of 20 (80%) | 49% | 0.5% | 9,535 | 20.7 months |

### Results from 2007 to 2019 (development)

| Horizon | Flagged | Method | Failures caught | Failing bank-quarters flagged | Flags followed by failure | False alarms | Median warning |
|---|---|---|---|---|---|---|---|
| 4 quarters | 5% | Equity / assets only | 498 of 535 (93%) | 75% | 8.0% | 18,443 | 9.6 months |
| 4 quarters | 5% | Peer score | 472 of 535 (88%) | 63% | 6.7% | 18,698 | 9.6 months |
| 4 quarters | 10% | Equity / assets only | 507 of 535 (95%) | 80% | 4.3% | 38,338 | 9.8 months |
| 4 quarters | 10% | Peer score | 515 of 535 (96%) | 82% | 4.4% | 38,297 | 10.3 months |
| 8 quarters | 5% | Equity / assets only | 499 of 535 (93%) | 53% | 11.8% | 16,690 | 11.5 months |
| 8 quarters | 5% | Peer score | 481 of 535 (90%) | 48% | 10.8% | 16,887 | 14.7 months |
| 8 quarters | 10% | Equity / assets only | 509 of 535 (95%) | 60% | 6.8% | 35,262 | 14.7 months |
| 8 quarters | 10% | Peer score | 517 of 535 (97%) | 67% | 7.5% | 35,001 | 19.5 months |

"Failing bank-quarters flagged" is stricter than "failures caught": it counts every quarter of the warning window, not just one. A false alarm is one flagged bank in one quarter, so a bank can count many times.

## Checks

- Tests cover ratio arithmetic, units, joins, missing data, look-ahead and every app page. All twelve ratios are also recalculated in pandas, separately from the SQL.
- 40 of 44 figures match reports published by the FDIC and by federal inspectors general for 4 failed banks, including Silicon Valley Bank. Securities losses added up over all banks are within 0.8% of the FDIC's own total. The 4 exceptions are explained in [docs/VERIFICATION.md](docs/VERIFICATION.md).

## Limits

- **Few recent failures.** There were 20 from 2020 to 2026-12-07. The 95% interval for the score's catch rate is 53% to 89%.
- **Reports are slow.** A deposit run can end a bank in days. Quarterly data cannot see it coming.
- **Amended data.** The API holds the latest version of each report. Republic First Bank, for example, restated three quarters in September 2023, and only the restated figures are available here.
- **Relative scores.** In a bad year, a bank that looks typical may still be weak.
- **Missing fair values.** Savings institutions did not report securities fair values in this data before 2012, so 9.6% of reports before then have no interest rate category.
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

Data: [FDIC BankFind Suite API](https://api.fdic.gov/banks/docs/), downloaded 2026-12-24. This project is not affiliated with or endorsed by the FDIC.
