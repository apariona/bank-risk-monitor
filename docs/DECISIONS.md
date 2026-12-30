# Decision log

Choices made while building this project, in order. Each says what was chosen, why, and what would change it.
"Before results" means the entry was committed before any backtest had been run; the git history shows the order.

## Set-up

**D-001. Separate project in its own folder and repository.** The working folder already held another finished project (Black Swan) with uncommitted edits and its own rules. Bank Risk Monitor lives in the `bank-risk-monitor/` subfolder with its own git repository, so it can be published alone and nothing in the other project was changed.

**D-002. Commit identity.** Commits use a GitHub no-reply address, not a personal email, because this history is meant to be published.

**D-003. Definition files moved.** The URLs `banks/risview_properties.yaml` and `banks/failure_properties.yaml` returned 404 on 2026-12-23. The same files are served under `banks/docs/`, and those were used.

**D-004. Terse field titles were checked against accounting identities.** The FDIC titles for `SCHA` and `SCAF` are only "SECURITIES-HA" and "SECURITIES-AF". Their meaning was confirmed on 12 sample quarters from 2004 to 2026 (see `docs/data_dictionary.md`), for example that total securities equal HTM + AFS + equity securities less the allowance for every bank.

## Method (before results)

**D-005. Twelve ratios in five categories, equal weights.** Capital, liquidity, interest rate risk, credit, earnings and growth each count 20%. There was no documented reason to prefer other weights, and tuning weights on a few hundred failures from one crisis would mostly fit that crisis.

**D-006. Tier 1 leverage ratio is the regulatory capital ratio.** It exists for every bank in every quarter. Risk-weighted ratios are missing for more than a third of banks since 2020, because small banks may opt out of them under the community bank leverage ratio rule.

**D-007. Unrealized securities losses.** Ratio = (HTM loss + AFS loss) / (book equity + AFS loss). Book equity already reflects AFS losses but not HTM losses, so the AFS loss is added back to the denominator and each loss counts once. Losses are pre-tax, because the API gives no bank-level tax effect; since the AFS loss in equity is after tax, the add-back is slightly too large and the ratio slightly understated. Net gains are set to zero: rewarding a large gain would reward owning long bonds just before rates rise.

**D-008. Trailing four-quarter ROA and charge-offs, not the API's year-to-date ratios.** Year-to-date annualised figures are noisy in the first quarter and not comparable across quarters. Trailing sums need four consecutive filings; otherwise the ratio is missing.

**D-009. Commercial real estate = construction + multifamily + all nonfarm nonresidential loans, over tier 1 capital plus the loan loss allowance.** The supervisory measure excludes owner-occupied property, but that split does not exist before 2007 and thrifts lacked it until 2012. One definition for the whole period was preferred to a break in the middle of the crisis. Levels are therefore higher than the supervisory ratio.

**D-010. When the logistic challenger may replace the score.** Written before any result was seen. Validation is walk-forward inside the development period (as-of dates from 2010, refitted each year on outcomes already known). The challenger is adopted as the flagging method only if, at the 5% flag rate and at **both** horizons, its bank-quarter recall beats the main score by at least 5 percentage points **and** the 95% bootstrap interval of the difference (resampling banks) lies above zero. If adopted, it becomes the headline flagging method, and the peer score stays in the app as the explanation of where a bank stands. Either way, all methods are run on the holdout and reported.

**D-011. Growth: two candidates, chosen on development data only.** Fast growth is a classic warning sign, but banks close to failure usually shrink. Candidate A treats high growth as risky. Candidate B treats distance from the peer median, in either direction, as risky. The one with the higher bank-quarter recall at the 5% flag rate, averaged over both horizons, is kept. No other part of the score is tuned.

**D-012. Peer groups by nominal asset size:** under $100M, $100M-$300M, $300M-$1B, $1B-$10B, $10B and over. The largest group is not split at $100B because only 10 to 34 banks are that large. A group under 30 banks merges with the next size down.

**D-013. Missing data.** Nothing is imputed in the score. A category needs at least half its ratios, a total needs four of five categories, and weights are rescaled over what is present. The app shows how many categories were used.

**D-014. Timing.** A quarter's data counts as public 60 days after quarter-end. Banks that failed or closed before that date are not in that quarter's ranking. A failure is "within 4 quarters" if it falls in the 12 months after the as-of date.

**D-015. What counts as a failure.** FDIC records with resolution type FAILURE. The 13 open-bank ASSISTANCE records of 2008-2009 (units of large groups that stayed open) are excluded. Distressed mergers without FDIC involvement do not appear as failures and count as false alarms if flagged.

**D-016. "Caught" and its denominator.** A failure is caught if the bank was flagged at least once in the 4 (or 8) quarters before it failed. A failed bank with no score counts as missed, not dropped. Because several chances to be flagged make this measure generous, the stricter bank-quarter recall is reported beside it.

**D-017. Baseline.** Rank all banks by equity/assets, lowest first, ignoring size. Same eligible banks, dates and flag counts as the score.

**D-018. Holdout boundaries.** The holdout is failures from 2020-01-01. For those failures, flags on as-of dates in 2018 and 2019 inside the warning window count, since that is what a user would have seen. Precision and false alarms use as-of dates from 2020-01-01 whose full window ends by the date of the failures data.

## After development results, before the holdout

**D-019. The logistic challenger is not adopted, and the D-010 rule was tightened to say so.** On validation the challenger cleared the D-010 bar against the main score at both horizons. But D-010 only compared it with the score. Against the one-ratio baseline it was level at 4 quarters and clearly worse at 8 (`outputs/backtest_development.json`). A model that needs twelve ratios to lose to one has not clearly won, so the same bar is now required against the baseline as well, and the challenger fails it. This is a change of rule after seeing development results. It was made before the holdout was opened, it can only make adoption harder, and the challenger is still run on the holdout and reported. *Worth reviewing.*

**D-020. Growth is measured as distance from the peer median, in both directions** (candidate B of D-011). It won on development data: average bank-quarter recall at the 5% flag rate was 55% against 40% for "high growth is risky" (`growth_choice` in `outputs/backtest_development.json`). The first complete run, with candidate A, is kept in `outputs/development_growth_high_run.json`.

**D-021. The main score is kept even though the baseline beat it on development data.** Ranking by equity/assets alone caught more of the 2005-2019 failures at the 5% flag rate than the twelve-ratio score did. The weights were not re-tuned to close the gap: equal weights were fixed in advance, and tuning them to a credit crisis would build that crisis into the score. The weaker result is reported as it is.

**D-022. Scores are rounded to six decimals before ranking.** Tests showed that floating-point summation order could reorder tied banks between runs. Fixed before the freeze.

**D-023. Method frozen.** `docs/method_freeze.json` holds a hash of the method settings, every SQL file and the backtest code. The holdout code refuses to run if any of them changes. The holdout code was first exercised on a stand-in window (2016-2019), which is entirely development data.

## After the holdout

**D-024. No method change after the holdout.** The frozen method was run once on 2020-onward failures and the result was committed. Later reruns with the same data gave identical outputs. No bug affecting the results was found.

**D-025. The FDIC news site was not used.** It answered automated requests with 403. Published figures were taken instead from FDIC and FDIC Inspector General reports hosted on sites that allow downloads (`docs/VERIFICATION.md`). Silicon Valley Bank was later checked against a Federal Reserve Inspector General report, and the industry total against the FDIC's own email bulletin.

**D-026. Documents are generated from templates.** The README, final report and interview guide take their backtest and data figures from `outputs/`, and a test fails if they disagree.

**D-027. No separate small-sample version was kept.** The full history downloaded in minutes, so the first working version already used all of it. The field checks were done on 12 sample quarters first.

**D-028. No licence file.** Choosing a licence is the owner's decision. Without one, others may read the public code but have no permission to reuse it.

## Review pass, after the first complete version

**D-029. Analysis of why the baseline does so well, added after the holdout.** `src/bankrisk/explore.py` looks at lead time, flag rates, single ratios, dropped categories and the publication delay. It uses holdout failures that had already been seen, so it can explain but not justify a change. The frozen files were not edited, and rerunning the backtest gave identical development and holdout files. Dropping the liquidity category would have improved development results. It was not dropped.

**D-030. Industry page.** It shows medians and totals over time and adds no new score. Dollar totals for securities losses start in 2012, because savings institutions are missing before then.

**D-031. Smaller database.** The raw tables are dropped after staging and the file is compacted. The raw downloads stay in `data/raw/`.

**D-032. Lint in CI, but no reformatting.** Reformatting the locked files would change their hash.

**D-033. A static results page beside the app.** Free Streamlit apps sleep when unused, so a visitor may have to wait. `docs/index.html` loads at once and links to the app. Its numbers come from `outputs/` through the same templates as the README. It holds no new analysis.

**D-034. The results page is a game.** The first version read like a report. The new one shows five pairs of real banks. The five failures were chosen by hand. The survivor is chosen by rule: the bank still open whose score was closest in the same quarter and size group. Survivors are not named, because looking like a failed bank on five numbers says little about them. All 20 pairs are counted in `outputs/game.json`, so the five shown cannot flatter the result. The README was cut to match, and the detail moved to `docs/METHOD.md`.

**D-035. Search order.** Banks whose current name contains the search come first, then the largest. Before this, "JPMorgan Chase Bank" opened a $72 million Dearborn charter.
