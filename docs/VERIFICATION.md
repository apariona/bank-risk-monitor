# Verification against published figures

`python run.py build` compares the pipeline's figures with numbers printed in reports by the FDIC and its Office of Inspector General (OIG). The published numbers are typed into [published_figures.csv](published_figures.csv) and the comparison is saved in [../outputs/verification.csv](../outputs/verification.csv). A match means equal at the precision the report prints.

| Bank | Source | What was compared |
|---|---|---|
| Signature Bank | [FDIC OIG, EVAL-24-02](https://www.fdicoig.gov/sites/default/files/reports/2023-10/EVAL-24-02.pdf), Table 3 | Assets, deposits, uninsured deposits and uninsured share, four dates |
| First Republic Bank | [FDIC's Supervision of First Republic Bank](https://archive.fdic.gov/view/fdic/14605/fdic_14605_DS1.pdf), Tables 1 and 2 | The same items for three year-ends, plus securities fair values |
| Republic First Bank | [FDIC OIG, EVAL-2025-01](https://www.fdicoig.gov/sites/default/files/reports/2025-03/EVAL-2025-01%20Material%20Loss%20Review%20of%20Republic%20First%20Bank.pdf), Tables 3, 11 and 12 | Leverage ratio on eight dates, and securities losses |

## The two figures that do not match

- **First Republic, held-to-maturity fair value, December 2022.** Published $23,587 million; ours is $23,587.5 million. This is a rounding difference.
- **Republic First, total securities losses, December 2023.** Published $556 million; ours is $425 million. The OIG table uses the bank's internal records for December 29, 2023. Ours uses the quarterly report for December 31. I could not find out why they differ this much, so treat this bank's securities losses with caution.

## What this does and does not show

It shows that field meanings, units and joins are right. It does not show that the banks' reports were right: the published figures ultimately come from the same filings. The three banks are all failed banks, because those are the ones the FDIC writes detailed reports about.

SVB's figures were not checked this way. The FDIC's news site refused automated requests, so its press releases were not used.

## Republic First shows the amended-data problem

The OIG report says the bank amended its reports for December 2022, March 2023 and June 2023 on September 22, 2023. The FDIC data matches the amended leverage ratios. A real user in mid-2023 would have seen different numbers, so the backtest is slightly too kind to every method for that bank.
