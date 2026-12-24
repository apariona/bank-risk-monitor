<!-- Generated from docs/templates/RESULTS.md by `python run.py report`. Edit the template, not this file. -->
# Why one ratio is hard to beat

The backtest found that a twelve-ratio score does not clearly beat equity / assets. This page looks at why.

**Read this first.** The analysis was written after the 2020 onward results were known. It explains the results and was not used to change the method. All of it is saved in [../outputs/exploration.json](../outputs/exploration.json). Unless stated otherwise, it uses the {{dev_score_4q5_n}} failures from 2007 to 2019, flags the riskiest 5% of banks, and looks four quarters ahead.

## 1. Low equity is a late sign, not an early one

Of the banks that failed from 2007 to 2019, {{dev_under2}} already had equity below two percent of assets on their last public report. Regulators generally have to close a bank around that point, so the ratio is close to the definition of failure.

Failures flagged, by how long before the failure the ranking was made:

{{lead_table}}

The ratio is well ahead in the last three quarters. The two are level at about four. The score is ahead at eight quarters. The p column is an exact paired test on the failures that only one method flagged. Eight comparisons were made, so one small p-value is weaker evidence than it looks.

The recent failures do not confirm the pattern. Eight quarters ahead, the score flagged {{lead_hold_8_score}} of {{lead_hold_8_n}} and the ratio {{lead_hold_8_eq}}.

## 2. The answer depends on how many banks you can review

Failures caught at different flag rates:

{{curve_table}}

The ratio wins when few banks are flagged. In the development period the two meet between 5% and 10%.

## 3. Capital, credit and earnings carry the signal

The score rebuilt without each category in turn. The first row is the full score.

{{loo_table}}

Leaving out capital, credit or earnings hurts. Leaving out liquidity would have helped, because banks that failed after 2008 did not look unusual on liquidity. This is the cost of equal weights. Liquidity was kept because the weights were fixed before any result was seen.

Uninsured deposits show how a signal can depend on the crisis. Ranking on that ratio alone flagged {{one_dev_uninsured_share}} of failing bank-quarters in 2007 to 2019, worse than picking at random, and {{one_hold_uninsured_share}} since 2020.

## 4. The assumed publication delay does not drive the result

Failures caught in the development period if reports became public after a different number of days:

{{lag_table}}

The order of the two methods is the same every time.

## What I would test next

A sensible next idea is a long-horizon score that is judged at eight quarters, where the full set of ratios seemed to help. It would need new failures to test it on, because these have now been seen.
