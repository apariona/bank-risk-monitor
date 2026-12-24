<!-- Generated from docs/templates/RESULTS.md by `python run.py report`. Edit the template, not this file. -->
# Why one ratio is hard to beat

The backtest found that a twelve-ratio score does not clearly beat equity / assets. This page looks at why.

**Read this first.** The analysis was written after the 2020 onward results were known. It explains the results and was not used to change the method. All of it is saved in [../outputs/exploration.json](../outputs/exploration.json). Unless stated otherwise, it uses the 535 failures from 2007 to 2019, flags the riskiest 5% of banks, and looks four quarters ahead.

## 1. Low equity is a late sign, not an early one

Of the banks that failed from 2007 to 2019, 44% already had equity below two percent of assets on their last public report. Regulators generally have to close a bank around that point, so the ratio is close to the definition of failure.

Failures flagged, by how long before the failure the ranking was made:

| Quarters before failure | Peer score | Equity / assets only | p |
|---|---|---|---|
| 1 | 396 | 496 | below 0.001 |
| 2 | 357 | 444 | below 0.001 |
| 3 | 309 | 373 | below 0.001 |
| 4 | 283 | 287 | 0.824 |
| 5 | 231 | 232 | 1.000 |
| 6 | 184 | 171 | 0.319 |
| 7 | 154 | 142 | 0.327 |
| 8 | 144 | 110 | 0.002 |

The ratio is well ahead in the last three quarters. The two are level at about four. The score is ahead at eight quarters. The p column is an exact paired test on the failures that only one method flagged. Eight comparisons were made, so one small p-value is weaker evidence than it looks.

The recent failures do not confirm the pattern. Eight quarters ahead, the score flagged 6 of 20 and the ratio 6.

## 2. The answer depends on how many banks you can review

Failures caught at different flag rates:

| Share flagged | Score, 2007 to 2019 | Ratio, 2007 to 2019 | Score, since 2020 | Ratio, since 2020 |
|---|---|---|---|---|
| 1% | 250 | 437 | 6 | 10 |
| 2% | 335 | 469 | 10 | 11 |
| 3% | 389 | 485 | 13 | 12 |
| 5% | 472 | 498 | 15 | 12 |
| 7.5% | 501 | 504 | 15 | 13 |
| 10% | 515 | 507 | 16 | 16 |
| 15% | 523 | 514 | 16 | 16 |
| 20% | 526 | 524 | 18 | 16 |
| 25% | 527 | 526 | 19 | 16 |

The ratio wins when few banks are flagged. In the development period the two meet between 5% and 10%.

## 3. Capital, credit and earnings carry the signal

The score rebuilt without each category in turn. The first row is the full score.

| Category left out | Failures caught | Failing bank-quarters flagged |
|---|---|---|
| None (full score) | 472 of 535 | 63% |
| Capital | 341 of 535 | 38% |
| Liquidity | 491 of 535 | 70% |
| Interest rate risk | 461 of 535 | 65% |
| Credit | 375 of 535 | 43% |
| Earnings and growth | 413 of 535 | 52% |

Leaving out capital, credit or earnings hurts. Leaving out liquidity would have helped, because banks that failed after 2008 did not look unusual on liquidity. This is the cost of equal weights. Liquidity was kept because the weights were fixed before any result was seen.

Uninsured deposits show how a signal can depend on the crisis. Ranking on that ratio alone flagged 2% of failing bank-quarters in 2007 to 2019, worse than picking at random, and 22% since 2020.

## 4. The assumed publication delay does not drive the result

Failures caught in the development period if reports became public after a different number of days:

| Assumed delay | Peer score | Equity / assets only |
|---|---|---|
| 30 days | 476 | 503 |
| 45 days | 474 | 501 |
| 60 days | 472 | 498 |
| 90 days | 466 | 491 |

The order of the two methods is the same every time.

## What I would test next

A sensible next idea is a long-horizon score that is judged at eight quarters, where the full set of ratios seemed to help. It would need new failures to test it on, because these have now been seen.
