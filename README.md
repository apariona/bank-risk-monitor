<!-- Generated from docs/templates/README.md by `python run.py report`. Edit the template, not this file. -->
# Bank Risk Monitor

Can public data show which banks are about to fail? I ranked every U.S. bank on twelve financial ratios, then checked the ranking against 555 real failures.

**[Play the two-minute version](https://apariona.github.io/bank-risk-monitor/)**

![Silicon Valley Bank's last report in the app](docs/screenshots/lookup.jpg)

## What I found

One plain ratio, equity divided by assets, does about as well as all twelve. I flagged the riskiest 5% of banks each quarter and gave each flag a year to come true:

| Failures caught | Twelve ratios | Equity / assets |
|---|---|---|
| 2007 to 2019 | 472 of 535 | 498 of 535 |
| Since 2020 | 15 of 20 | 12 of 20 |
| Since 2020, without SVB, Signature and First Republic | 12 of 17 | 12 of 17 |

I left those three out of the last row because I chose the ratios knowing how they ended.

Almost every flag is a false alarm: only 0.6% since 2020 were followed by a failure within a year. The ratio's lead before 2020 comes from the last few months, when a failing bank's equity is nearly gone. [Here's why](docs/RESULTS.md).

## How I kept it honest

- A report only counts 60 days after the quarter ends, so the test never uses numbers that weren't public yet.
- I built the method on failures through 2019 and locked it. Then I ran it on 2020 onward.
- 40 of 44 figures match published government reports. The [other 4 are listed](docs/VERIFICATION.md).

## Run it

Needs Python 3.12. In PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py app
```

| Task | Command |
|---|---|
| Open the app | `.\.venv\Scripts\python.exe run.py app` |
| Download new FDIC data and rebuild the app's data | `.\.venv\Scripts\python.exe run.py refresh` |
| Rerun the backtest and update the numbers in the docs | `.\.venv\Scripts\python.exe run.py backtest` |
| Run the tests | `.\.venv\Scripts\python.exe -m pytest` |

The backtest needs the full database, so run `refresh` once first. It downloads about 90 quarters (several minutes) and resumes if interrupted. On macOS or Linux, use `.venv/bin/python` instead.

## Read more

[Method and full results](docs/METHOD.md) · [Decisions, including the ones I changed](docs/DECISIONS.md) · [Data dictionary](docs/data_dictionary.md) · [Deployment](docs/DEPLOY.md)

Built with Python, DuckDB SQL, scikit-learn, Plotly and Streamlit on data from the [FDIC](https://api.fdic.gov/banks/docs/), downloaded 2026-12-24. This is a student project. It isn't financial advice and isn't connected to the FDIC.
