<!-- Generated from docs/templates/INTERVIEW_GUIDE.md by `python run.py report`. Edit the template, not this file. -->
# Interview guide

## The project in three sentences

I ranked every FDIC-insured bank against banks of similar size on twelve ratios and combined the ranks into a score. I then checked whether a high score would have warned about real failures, using only data that was public at the time. It did warn about many, but not clearly better than one simple ratio, and most warnings were false alarms.

## The twelve ratios

**Capital: how much loss can the bank absorb?**
- **Equity / assets.** What the owners would have left if every asset were sold at book value and every debt paid, as a share of assets. A bank at 5% is wiped out by a 5% fall in asset values.
- **Tier 1 leverage ratio.** The regulators' version: core capital over average assets. I used it instead of a risk-weighted ratio because small banks have been allowed to stop reporting those since 2020.

**Liquidity: can it pay people who want their money back?**
- **Uninsured deposits / deposits.** Deposits above the insurance limit, now $250,000. These customers have a reason to run.
- **Cash and securities / assets.** What can be turned into cash quickly.
- **Loans / deposits.** Loans are hard to sell quickly, so a high ratio leaves less room.

**Interest rate risk: what have rising rates already cost?**
- **Unrealized securities losses / equity.** When rates rise, older bonds lose value. "Available for sale" (AFS) losses already reduce book equity. "Held to maturity" (HTM) losses do not; they appear only in a note. I add both losses and divide by equity before those marks, so each loss counts once.

**Credit: are loans going bad?**
- **Noncurrent loans.** At least 90 days late, or no longer accruing interest.
- **Net charge-offs.** Loans written off over four quarters, less recoveries.
- **Commercial real estate / capital.** Concentration in property lending, the main weakness in the 2008 to 2012 failures.

**Earnings and growth**
- **Return on assets.** Profit is the first cushion against losses.
- **Asset and deposit growth over one year.** Very fast growth and rapid shrinking are both unusual, so I measure distance from the peer median.

## The main choices

| Choice | Why |
|---|---|
| Rank within size groups | A small rural bank and a national bank run different businesses. Ranking also stops one extreme value from dominating. |
| Equal category weights | I had no documented reason for others, and tuned weights would mostly learn the 2008 crisis. |
| {{lag}}-day delay | Reports are not public on the last day of the quarter. Using them early would be cheating. |
| Lock before the holdout | Once you see test results it is easy to adjust the method without noticing. A hash in the code blocks that. |
| Never fill in missing values | A guess looks like data. A bank with too little data gets no score, and the app says why. |

## Fifteen likely questions

**1. What is your main finding?**
The score did not clearly beat equity / assets. At the 5% setting it caught {{hold_score_4q5_caught}} of {{hold_score_4q5_n}} failures since 2020, against {{hold_eq_4q5_caught}} for the single ratio. Without the three big 2023 failures they tied at {{ex_score_4q5_caught}} of {{ex_score_4q5_n}}. On 2007 to 2019 failures the single ratio was better, {{dev_eq_4q5_share}} against {{dev_score_4q5_share}}.

**2. Then why is the project worth anything?**
Because I tested it fairly and can say how good it is. The score also explains where a bank stands and why, which one ratio cannot do.

**3. Why is equity / assets so hard to beat?**
Regulators must act when capital gets very low, so low capital is close to the definition of failing. Among banks that failed from 2007 to 2019, {{dev_under2}} were already below two percent equity on their last report. So the ratio is strongest just before failure: one quarter ahead it flagged {{lead_dev_1_eq}} of {{lead_dev_1_n}}, against {{lead_dev_1_score}} for my score. Eight quarters ahead my score flagged more, {{lead_dev_8_score}} against {{lead_dev_8_eq}}. I found that after the holdout, and recent failures do not confirm it, so I call it an idea to test and not a result.

**4. Would it have caught Silicon Valley Bank?**
Partly. It was in the riskiest 5% in {{svb_flagged5}} of the {{svb_n}} quarters before it failed, but not in the last two. On its last report it ranked riskier than {{svb_last}} of all banks. Its interest rate category was at {{svb_rate}} out of 100, but its loans looked healthy, and averaging hid that. Its liquidity category was only {{svb_liquidity}}: nearly all its deposits were uninsured, but it also held a lot of securities, and the score treats those as easy to sell. SVB showed that securities carrying large losses are not.

**5. Isn't that hindsight?**
Yes, partly. I chose the ratios knowing about 2023, so I report results with and without those three banks.

**6. What is look-ahead bias, and how did you prevent it?**
Using information you would not have had. I delay each report {{lag}} days, remove banks that had already failed, and train models only on outcomes known by then. A test adds future data and checks that past scores do not change. One gap remains: the FDIC data includes later corrections.

**7. Why not lead with accuracy?**
Almost no banks fail. A model that never flags anyone would be more than 99% accurate and useless. I report failures caught, precision and false alarms instead.

**8. Your precision is {{hold_score_4q5_precision}}. Isn't that terrible?**
It is low because failures are rare: flagging 5% of thousands of banks every quarter must produce mostly false alarms. That makes it a tool for deciding where to look first, not a prediction.

**9. Why didn't you use the logistic regression?**
It beat my score on development data. Against equity / assets, the gain in recall was {{gain_eq_4q}} points at four quarters (95% interval {{gain_eq_4q_ci}}) and {{gain_eq_8q}} points at eight. If a model with twelve inputs cannot beat one ratio, I should not add it.

**10. Did you change any rule after seeing results?**
One. My first adoption rule compared the logistic model only with my score. After seeing development results I also required it to beat the baseline. That was before the holdout, it made the rule stricter, and it is in the decision log.

**11. How do you avoid double-counting unrealized losses?**
AFS losses are already deducted from equity, HTM losses are not. I add the AFS loss back to equity and then divide total losses by that. Two banks with the same bonds and the same loss get the same ratio, whichever label they use. A test checks this.

**12. How did you handle missing data?**
I never fill it in. A category needs at least half its ratios and a score needs four of five categories. The biggest gap is savings institutions before 2012, which did not report securities fair values in this data.

**13. How do you know the numbers are right?**
I recalculated every ratio in pandas, separately from the SQL. I also compared {{verify_n}} figures for {{verify_banks}} banks with reports by the FDIC and federal inspectors general: {{verify_ok}} match, and I can list the {{verify_miss}} that do not. Adding up securities losses over every bank also lands within {{industry_max_diff}} of the FDIC's total.

**14. What does it miss?**
Problems that are not in the numbers, such as fraud or management, and anything faster than a quarter, such as a run. At the 5% setting it missed {{missed_n}} of {{hold_score_4q5_n}} recent failures.

**15. What would you do next?**
Use the original reports instead of amended ones, which removes the last look-ahead gap. Then add market data such as stock prices for listed banks, since prices move faster than quarterly reports. I would test both the same way, on failures that have not happened yet.

## A 60-second demo

1. **Lookup, 15 seconds.** Search `24735`. "This is Silicon Valley Bank's last report. It ranks riskier than most large banks. The chart shows why: capital and interest rate risk, not loans."
2. **Drivers, 10 seconds.** Point at uninsured deposits and unrealized losses. "Nearly all of its deposits were uninsured, and its bond losses were almost as large as its equity."
3. **Backtest, 25 seconds.** "I locked the method, then tested it on failures since 2020. It caught {{hold_score_4q5_caught}} of {{hold_score_4q5_n}}. One simple ratio caught {{hold_eq_4q5_caught}}, and the difference is the 2023 failures I already knew about. So I don't claim it's better."
4. **Close, 10 seconds.** "Most flags are false alarms. It tells you where to look first. It doesn't predict failures."
