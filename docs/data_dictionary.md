# Data dictionary

Source: FDIC BankFind Suite API, `https://api.fdic.gov/banks/`. Definitions were read from the FDIC's own files on 2026-12-23: [financial fields](https://api.fdic.gov/banks/docs/risview_properties.yaml), [failure fields](https://api.fdic.gov/banks/docs/failure_properties.yaml), [institution fields](https://api.fdic.gov/banks/docs/institution_properties.yaml).

**Units.** Dollar amounts are thousands of US dollars. Ratios are percentages (5.0 means 5%).

## Financial fields (`/financials`)

"FDIC title" is quoted from the definition file. "Confirmed by" describes a check on 12 sample quarters from 2004 to 2026, used where the title alone was too short to rely on.

| Field | FDIC title | Used as | Confirmed by |
|---|---|---|---|
| CERT | FDIC Certificate # | Bank identifier | Unique with REPDTE |
| REPDTE | Report Date | Quarter-end | |
| NAME, CITY, STALP | Institution name, city, state code | Display and search | |
| BKCLASS | Institution class | Excludes OI (insured branches of foreign banks) | OI rows have no equity |
| INSFDIC | FDIC-Insured flag | Keeps insured banks only | |
| CALLFORM | Call Form Number | Shows report type; 100 appears only for savings institutions before 2012 | |
| ENDEFYMD | Inactive date | Removes banks already closed on the as-of date | 99991231 for open banks |
| ASSET | Total assets | Denominator and peer group | |
| DEP | Total deposits | Loans / deposits, growth | |
| DEPDOM | Deposits held in domestic offices | Denominator of uninsured share | |
| EQ | Equity capital | Equity / assets | EQ / ASSET equals the FDIC's EQV |
| RBCT1 | Tier 1 RBC-PCA | Leverage ratio, real estate denominator | RBCT1 / AVASSETJ equals RBC1AAJ |
| AVASSETJ | Average assets-adjusted-PCA | Leverage ratio denominator | Same |
| RBC1AAJ | Leverage ratio-PCA | Check only | |
| DEPUNINS | Estimated uninsured deposits in domestic offices and insured branches | Uninsured share | |
| CHBAL | Cash & due from depository inst | Cash and securities | |
| SC | Securities | Cash and securities | SC = SCHA + SCAF + equity securities - allowance |
| LNLSNET | Loans and leases-net | Loans / deposits | LNLSNET / DEP equals LNLSDEPR |
| LNLSGR | Loans and leases-total | Loan ratio denominator | |
| SCHA | Securities-HA | Held-to-maturity at amortized cost | The identity for SC |
| SCHF | Total held-to-maturity at fair value | Unrealized loss | |
| SCAA | Total available-for-sale at amortized cost | Unrealized loss | |
| SCAF | Securities-AF | Available-for-sale at fair value | The identity for SC |
| NCLNLS | Total N/C-loans & leases | Noncurrent loans | Equals nonaccrual plus 90 days past due |
| NCLNLSR | N/C loans to gross loans | Check only | |
| NTLNLSQ | Total loan net charge-offs, quarterly | Four-quarter charge-offs | |
| LNRECONS | RE construction & land develop | Commercial real estate | |
| LNREMULT | RE multifamily | Commercial real estate | |
| LNRENRES | RE nonfarm nonresidential prop | Commercial real estate | Owner-occupied plus other, from 2008 |
| LNATRES | Allow for loans loss adjusted | Real estate denominator | |
| NETINCQ | Net income - quarterly | Four-quarter return on assets | |
| ROA | Return on assets | Check only | |

## Failure and institution fields

| Field | Used as |
|---|---|
| CERT, NAME, CITY, PSTALP | Identify the failed bank |
| FAILDATE | Failure date |
| RESTYPE | Keeps FAILURE; drops ASSISTANCE (help to banks that stayed open) |
| RESTYPE1, QBFDEP | Downloaded, not used |
| QBFASSET | Assets at the last report before failure |
| COST | Estimated loss; stored, not shown |
| ACTIVE, ENDEFYMD (`/institutions`) | Current status and closing date |

## Ratios

| Ratio | Formula | Missing when |
|---|---|---|
| Equity / assets | EQ / ASSET | Never in this data |
| Tier 1 leverage ratio | RBCT1 / AVASSETJ | AVASSETJ is not positive |
| Uninsured deposits | DEPUNINS / DEPDOM | No domestic deposits, or the share is outside 0% to 105% |
| Cash and securities / assets | (CHBAL + SC) / ASSET | |
| Loans / deposits | LNLSNET / DEP | |
| Unrealized securities losses / equity | (SCHA - SCHF + SCAA - SCAF) / (EQ + SCAA - SCAF); gains count as zero | Fair values not reported |
| Noncurrent loans | NCLNLS / LNLSGR | No loans |
| Net charge-offs | Four quarters of NTLNLSQ / average LNLSGR over five quarter-ends | Any quarter missing, or no loans |
| Commercial real estate / capital | (LNRECONS + LNREMULT + LNRENRES) / (RBCT1 + LNATRES) | |
| Return on assets | Four quarters of NETINCQ / average ASSET over five quarter-ends | Any quarter missing |
| Asset growth, deposit growth | Value / same quarter last year - 1 | No report a year earlier |

If capital is zero or negative, the two ratios that divide by it are recorded as infinite and ranked worst.

## Gaps and definition changes

- **Fair values (SCHF, SCAA)** are missing for savings institutions that filed Thrift Financial Reports, through 2011. The exact share is in `outputs/data_quality.json`.
- **Uninsured deposits** are estimates. The API also has `DEPUNA`, which is mostly zero for small banks after 2006; `DEPUNINS` is filled for all of them. The insurance limit rose from $100,000 to $250,000 in October 2008, so levels before and after are not comparable. Ranks within one quarter are.
- **Securities (SC)** treat equity securities differently from 2018 and subtract a credit loss allowance from 2020. The effect on the ratio is small.
- **Risk-weighted capital ratios** are missing for more than a third of banks from 2020, so they are not used.
- **Owner-occupied real estate** cannot be separated before 2007, so it is included throughout.
- **2004 data** is downloaded only to calculate four-quarter ratios and growth for 2005.
- **Amendments.** The API returns the latest version of each report.
