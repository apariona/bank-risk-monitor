# Verification against published figures

`python run.py build` compares the pipeline's figures with numbers printed in reports by the FDIC, its Office of Inspector General (OIG) and the Federal Reserve's OIG. The published numbers are typed into [published_figures.csv](published_figures.csv) and the comparison is saved in [../outputs/verification.csv](../outputs/verification.csv). A match means equal at the precision the report prints.

| Bank | Source | What was compared |
|---|---|---|
| Signature Bank | [FDIC OIG, EVAL-24-02](https://www.fdicoig.gov/sites/default/files/reports/2023-10/EVAL-24-02.pdf), Table 3 | Assets, deposits, uninsured deposits and uninsured share, four dates |
| First Republic Bank | [FDIC's Supervision of First Republic Bank](https://archive.fdic.gov/view/fdic/14605/fdic_14605_DS1.pdf), Tables 1 and 2 | The same items for three year-ends, plus securities fair values |
| Republic First Bank | [FDIC OIG, EVAL-2025-01](https://www.fdicoig.gov/sites/default/files/reports/2025-03/EVAL-2025-01%20Material%20Loss%20Review%20of%20Republic%20First%20Bank.pdf), Tables 3, 11 and 12 | Leverage ratio on eight dates, and securities losses |
| Silicon Valley Bank | [Federal Reserve OIG, 2023-SR-B-013](https://oig.federalreserve.gov/reports/board-material-loss-review-silicon-valley-bank-sep2023.pdf) | Uninsured share at the end of 2022, and securities losses at the ends of 2021 and 2022 |
| All insured banks | [FDIC press release, February 28, 2023](https://content.govdelivery.com/accounts/USFDIC/bulletins/34b9b1c) | Total securities losses, December 2022 |

## The bank figures that do not match

- **First Republic, held-to-maturity fair value, December 2022.** Published $23,587 million; ours is $23,587.5 million. This is a rounding difference.
- **Republic First, total securities losses, December 2023.** Published $556 million; ours is $425 million. The OIG table uses the bank's internal records for December 29, 2023. Ours uses the quarterly report for December 31. I could not find out why they differ this much, so treat this bank's securities losses with caution.
- **Silicon Valley Bank, securities losses, December 2021.** The OIG reports about $1.3 billion held to maturity and $313 million available for sale. Ours are $975 million and $147 million. The December 2022 figures do match. One possible reason is that the OIG counted only the securities that had lost value, while the FDIC fields used here net gains against losses. That would matter at the end of 2021, when some holdings still had gains, and hardly at all a year later. I could not confirm it.

## The industry total

Added up over every bank, held-to-maturity losses at December 2022 are $340.4 billion against $340.9 billion published. Available-for-sale losses are $277.3 billion against $279.5 billion, and the total is $617.7 billion against $620.4 billion. An exact match is not expected. The published total was fixed in February 2023, while this data includes later corrections.

## What this does and does not show

It shows that field meanings, units and joins are right. It does not show that the banks' reports were right: the published figures ultimately come from the same filings. The four banks are all failed banks, because those are the ones that get detailed public reports. The industry total covers the rest only as a sum.

## Republic First shows the amended-data problem

The OIG report says the bank amended its reports for December 2022, March 2023 and June 2023 on September 22, 2023. The FDIC data matches the amended leverage ratios. A real user in mid-2023 would have seen different numbers, so the backtest is slightly too kind to every method for that bank.
