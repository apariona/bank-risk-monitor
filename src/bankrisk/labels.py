"""Plain-English names and definitions, shared by the app and the docs."""

METRICS = {
    "equity_assets": ("Equity / assets", "Book equity as a share of total assets. Lower is riskier."),
    "leverage_ratio": ("Tier 1 leverage ratio", "Tier 1 capital over average assets, as defined by regulators. Lower is riskier."),
    "uninsured_share": ("Uninsured deposits", "Estimated uninsured share of domestic deposits. Higher is riskier."),
    "cash_sec_assets": ("Cash and securities / assets", "Balances that can be raised quickly. Lower is riskier."),
    "loans_deposits": ("Loans / deposits", "Net loans over total deposits. Higher is riskier."),
    "unrealized_loss_eq": ("Unrealized securities losses / equity",
                           "Losses on held-to-maturity and available-for-sale securities, over equity before those marks. Higher is riskier."),
    "noncurrent_loans": ("Noncurrent loans", "Loans 90+ days past due or not accruing interest, over total loans. Higher is riskier."),
    "net_chargeoffs": ("Net charge-offs", "Loans written off less recoveries over four quarters, over average loans. Higher is riskier."),
    "cre_capital": ("Commercial real estate / capital",
                    "Construction, multifamily and nonresidential property loans over tier 1 capital plus loan loss allowance. Higher is riskier."),
    "roa": ("Return on assets", "Net income over four quarters, over average assets. Lower is riskier."),
    "asset_growth": ("Asset growth, 1 year", "Growth far from the peer median in either direction is treated as riskier."),
    "deposit_growth": ("Deposit growth, 1 year", "Growth far from the peer median in either direction is treated as riskier."),
}
CATEGORIES = {"capital": "Capital", "liquidity": "Liquidity", "rate": "Interest rate risk",
              "credit": "Credit", "earnings": "Earnings and growth"}
METHODS = {"score": "Peer score", "equity_assets": "Equity / assets only",
           "logistic_4q": "Logistic regression", "logistic_8q": "Logistic regression"}


def bank_name(raw: str) -> str:
    """FDIC failure records are in capitals; make them readable without mangling abbreviations."""
    keep = {"FSB", "NB", "FS&LA", "B&T", "NA"}
    small = {"OF", "AND", "THE"}
    words = [w if w in keep else w.lower() if w in small and i else w.title() for i, w in enumerate(raw.split())]
    return " ".join(words)


def money(thousands) -> str:
    v = float(thousands) * 1000
    for size, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(v) >= size:
            return f"${v / size:,.1f}{unit}"
    return f"${v:,.0f}"
