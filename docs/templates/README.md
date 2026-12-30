<!-- Generated from docs/templates/README.md by `python run.py report`. Edit the template, not this file. -->
# Bank Risk Monitor

Can public data show which banks are about to fail? I ranked every U.S. bank on twelve financial ratios, then checked the ranking against {{total_failures}} real failures.

{{live_links}}

![Silicon Valley Bank's last report in the app](docs/screenshots/lookup.jpg)

## What I found

One plain ratio, equity divided by assets, does about as well as all twelve. I flagged the riskiest 5% of banks each quarter and gave each flag a year to come true:

| Failures caught | Twelve ratios | Equity / assets |
|---|---|---|
| 2007 to 2019 | {{dev_score_4q5_caught}} of {{dev_score_4q5_n}} | {{dev_eq_4q5_caught}} of {{dev_eq_4q5_n}} |
| Since 2020 | {{hold_score_4q5_caught}} of {{hold_score_4q5_n}} | {{hold_eq_4q5_caught}} of {{hold_eq_4q5_n}} |
| Since 2020, without SVB, Signature and First Republic | {{ex_score_4q5_caught}} of {{ex_score_4q5_n}} | {{ex_eq_4q5_caught}} of {{ex_eq_4q5_n}} |

I left those three out of the last row because I chose the ratios knowing how they ended.

Almost every flag is a false alarm: only {{hold_score_4q5_precision}} since 2020 were followed by a failure within a year. The ratio's lead before 2020 comes from the last few months, when a failing bank's equity is nearly gone. [Here's why](docs/RESULTS.md).

## How I kept it honest

- A report only counts {{lag}} days after the quarter ends, so the test never uses numbers that weren't public yet.
- I built the method on failures through 2019 and locked it. Then I ran it on 2020 onward.
- {{verify_ok}} of {{verify_n}} figures match published government reports. The [other {{verify_miss}} are listed](docs/VERIFICATION.md).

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

Built with Python, DuckDB SQL, scikit-learn, Plotly and Streamlit on data from the [FDIC](https://api.fdic.gov/banks/docs/), downloaded {{downloaded}}. This is a student project. It isn't financial advice and isn't connected to the FDIC.
