import pandas as pd
import streamlit as st

import common as c

cfg = c.load_config()["method"]
dq = c.output("data_quality.json")
hold = c.output("backtest_holdout.json")
st.title("Methodology")
st.markdown(f"""
Each quarter, every bank is ranked against banks of similar size on twelve ratios. The ranks are averaged into five
category scores and then one score from 0 to 100. A score of 50 is typical for the peer group. A higher score means
riskier than peers, not that a bank is likely to fail.

**Data.** FDIC BankFind Suite, {c.quarter(dq['first_quarter'])} to {c.quarter(dq['last_quarter'])}:
{dq['bank_quarters']:,} quarterly reports from {dq['banks']:,} insured banks, including banks that no longer exist.
""")
st.header("The twelve ratios")
way = {"high": "Higher is riskier", "low": "Lower is riskier", "two_sided": "Far from the peer median is riskier"}
st.table(pd.DataFrame([{
    "Category": c.CATEGORIES[m["category"]], "Ratio": c.METRICS[k][0], "Direction": way[m["riskier"]],
    "Definition": c.METRICS[k][1].rsplit(". ", 1)[0].rstrip(".") + "." if m["riskier"] != "two_sided"
                  else "Change from the same quarter one year earlier.",
    "Missing": f"{dq['missing_percent'][k]['all']:.1f}%",
} for k, m in cfg["metrics"].items()]).set_index("Category"))
st.header("How the score is built")
st.markdown(f"""
1. **Peer groups by total assets:** {', '.join(g['label'] for g in cfg['peer_groups'])}. A group with fewer than
   {cfg['min_peer_size']} banks is merged with the next size down.
2. **Percentiles.** Each ratio becomes a rank within the peer group, from 0 (least risky) to 100 (riskiest). Tied banks
   share the middle rank. Using ranks means one extreme value cannot distort the score.
3. **Categories.** Capital, liquidity, interest rate risk, credit, and earnings and growth are averages of their ratios.
4. **Total.** The five categories count equally. No reason was found to weight them differently that would not simply fit
   the last crisis.

**Missing data** is never filled in. A category needs at least half its ratios and a score needs at least
{cfg['min_categories']} of 5 categories. The main gap is securities fair values: savings institutions did not report them
in this data before 2012, so {dq['missing_percent']['unrealized_loss_eq']['before_2012']:.1f}% of reports before then
have no interest rate category.

**Unrealized losses are counted once.** Losses on available-for-sale securities already reduce book equity, while losses on
held-to-maturity securities do not. The ratio adds both losses together and divides by equity before those marks.
""")
st.header("How the backtest works")
st.markdown(f"""
- **No look-ahead.** A report counts as public {cfg['reporting_lag_days']} days after quarter-end. Rankings and fitted
  models use only what was available on that date.
- **Method first, then the test.** The method was developed on failures through 2019 and committed. The test on failures
  from 2020 was then run with the method locked.
- **Baseline.** Ranking banks by equity / assets alone.
- **Challenger.** A logistic regression on the same twelve percentiles was tried. It was not adopted, because it did not
  beat the equity / assets baseline on the development period.
- **Later analysis.** The section on why one ratio is hard to beat was written after the 2020 onward results were known.
  It did not change the method.
- **Failures** are FDIC failure records. Assistance to banks that stayed open is excluded, and so are mergers of troubled
  banks that never became FDIC failures.
""")
st.header("Limits")
st.markdown("""
- Quarterly reports are slow. A deposit run can happen within days, long after the last report was filed.
- The score is relative. In a bad year, an average score can still mean a weak bank.
- Uninsured deposits are FDIC estimates, and are less exact for banks under $1 billion.
- Commercial real estate includes owner-occupied property, so it reads higher than the ratio supervisors use.
- Mergers can look like fast growth.
- Fraud, management quality and news are not in the data.
""")
st.header("Source")
st.markdown("[FDIC BankFind Suite API](https://api.fdic.gov/banks/docs/). Figures reflect amendments made up to the "
            f"download date, {c.day(dq['sources']['financials']['downloaded_at'][:10])}. This project is not affiliated "
            f"with or endorsed by the FDIC. Failure records run through {c.day(hold['period']['failures_through'])}.")
