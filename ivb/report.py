"""Markdown helpers and the published numbers the reproduction is compared against."""

from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- PDF 1/2 (identical figures in both)
# MultiCharts run, NQ 5 min, 1 contract, no costs, 2021-01-01 .. 2026-04-16 (trades 2021-01-05 .. 2026-04-14)
PDF_BASE = {
    "Net Profit": 165_715.00, "Gross Profit": 707_715.00, "Gross Loss": -542_000.00,
    "Adjusted Net Profit": 104_147.13, "Adjusted Gross Profit": 675_412.38, "Adjusted Gross Loss": -571_265.25,
    "Select Net Profit": 146_480.00, "Select Gross Profit": 499_105.00, "Select Gross Loss": -352_625.00,
    "Account Size Required": 22_215.00, "Return on Account": 7.4596, "Return on Initial Capital": 1.6572,
    "Max Strategy Drawdown": -25_295.00, "Max Strategy Drawdown (%)": -0.1763,
    "Max Close To Close Drawdown": -22_215.00, "Max Close To Close Drawdown (%)": -0.1655,
    "Return on Max Strategy Drawdown": 6.55, "Profit Factor": 1.31, "Adjusted Profit Factor": 1.18,
    "Select Profit Factor": 1.42, "Max # Contracts Held": 1, "Slippage Paid": 0.0, "Commission Paid": 0.0,
    "Annual Rate of Return": 0.3138, "Monthly Rate of Return": 0.0262, "Buy & Hold Return": 67_059.10,
    "Avg Monthly Return": 2_589.30, "Monthly Return StDev": 6_340.09, "Sharpe (monthly x sqrt 12)": 1.41,
    "Total # of Trades": 823, "Percent Profitable": 0.5832,
    "Number Winning Trades": 480, "Number Losing Trades": 343, "Number Even Trades": 0, "Avg Trade": 201.35,
    "Average Winning Trade": 1_474.41, "Average Losing Trade": -1_580.17, "Ratio Avg Win / Avg Loss": 0.93,
    "Largest Winning Trade": 9_825.00, "Largest Losing Trade": -8_525.00, "Avg # Bars in All Trades": 37,
    "Avg # Bars in Winning Trades": 39.6, "Avg # Bars in Losing Trades": 33.4,
    "Avg # Bars Between All Trades": 418.6, "Max Consecutive Winners": 12, "Max Consecutive Losers": 5,
    "Avg Consecutive Winners": 2.39, "Avg Consecutive Losers": 1.71, "Years": 5.28, "Months": 64,
}
# §08: $4.50/contract commission + $5 slippage (MultiCharts-native)
PDF_COST = {
    "Net Profit": 151_013.00, "Gross Profit": 699_570.00, "Gross Loss": -548_557.00,
    "Adjusted Net Profit": 89_508.79, "Return on Initial Capital": 1.5101, "Return on Account": 6.7019,
    "Max Strategy Drawdown": -25_897.00, "Max Strategy Drawdown (%)": -0.1825,
    "Return on Max Strategy Drawdown": 5.83, "Profit Factor": 1.28, "Annual Rate of Return": 0.2860,
    "Avg Monthly Return": 2_359.58, "Slippage Paid": 7_295.00, "Commission Paid": 7_407.00,
    "Percent Profitable": 0.5772, "Total # of Trades": 823, "Number Winning Trades": 475,
    "Number Losing Trades": 348, "Avg Trade": 183.49, "Average Winning Trade": 1_472.78,
    "Average Losing Trade": -1_576.31, "Ratio Avg Win / Avg Loss": 0.93, "Largest Winning Trade": 9_811.00,
    "Largest Losing Trade": -8_544.00,
}
PDF_SHUFFLE = {"n_perm": 1000, "base_dd": 22_215, "min_dd": 16_055, "max_dd": 61_680, "p95": 55_000}
PDF_EV = {"n": 820, "ev": 194.26, "ev_r": 0.1295, "ci": (65.62, 323.70), "ci_r": (0.0437, 0.2158), "p_le0": 0.001}
PDF_MC = {"n_sims": 20_000, "n_trades": 821,
          "dd_pct": {50: 28_838, 75: 35_857, 90: 44_372, 95: 50_521, 99: 64_458},
          "term_pct": {50: 159_588, 75: 194_849, 90: 228_861, 95: 248_083, 99: 283_204}, "p_dd_ge": 0.994}
PDF_BINOM = (0.550, 0.617)

# ---------------------------------------------------------------- Conti's video (youtu.be/wm6XQFw1GHI, 2026-05-25)
VIDEO = {
    "full, delta on": {"trades": 846, "net": 182_000, "max_dd": 25_300, "pf": 1.33, "win": 0.58, "ratio": 7.2},
    "full, delta off": {"net": 170_000, "max_dd": 26_500},
    "full, delta off, fixed $ risk": {"net": 317_000, "ratio": 8.7},
    "H1 delta off": {"net": 55_000, "max_dd": 25_000, "ratio": 2.0},
    "H1 delta on": {"net": 52_000},
    "H1 fixed $ risk": {"net": 96_000, "max_dd": 29_000, "ratio": 3.3},
    "H2 delta off": {"net": 115_000, "max_dd": 26_500, "ratio": 4.3},
    "H2 fixed $ risk": {"net": 221_000, "max_dd": 37_000, "ratio": 6.0},
}


def money(v: float, dec: int = 0) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    s = f"${abs(v):,.{dec}f}"
    return f"-{s}" if v < 0 else s


def pct(v: float, dec: int = 2) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    return f"{100 * v:.{dec}f}%"


def num(v: float, dec: int = 2) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    if isinstance(v, (int, np.integer)):
        return f"{v:,d}"
    return f"{v:,.{dec}f}"


def md_table(df: pd.DataFrame, index: bool = True) -> str:
    """Plain GitHub markdown table from a DataFrame whose cells are already strings (or plain values)."""
    d = df.copy()
    cols = ([d.index.name or ""] if index else []) + [str(c) for c in d.columns]
    rows = []
    for idx, r in d.iterrows():
        cells = ([str(idx)] if index else []) + [str(x) for x in r.tolist()]
        rows.append("| " + " | ".join(cells) + " |")
    head = "| " + " | ".join(cols) + " |"
    sep = "|" + "|".join(["---"] * len(cols)) + "|"
    return "\n".join([head, sep] + rows)


def rows_table(rows: list[list], headers: list[str]) -> str:
    head = "| " + " | ".join(headers) + " |"
    sep = "|" + "|".join(["---"] * len(headers)) + "|"
    return "\n".join([head, sep] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])
