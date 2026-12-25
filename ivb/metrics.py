"""MultiCharts-style Strategy Performance Summary, Total Trade Analysis, costs and equity curves.

Definitions checked against the PDF's own numbers (823 trades, 480 W / 343 L):

* Adjusted Gross Profit = (W - sqrt(W)) x avg win = (480 - 21.909) x 1,474.41 = 675,412  (PDF 675,412.38)
* Adjusted Gross Loss   = (L + sqrt(L)) x avg loss = (343 + 18.520) x 1,580.17 = 571,265  (PDF 571,265.25)
* Account Size Required = |max close-to-close drawdown| (PDF: both 22,215)
* Return on Account     = net profit / account size required (165,715 / 22,215 = 745.96 %)
* Annual Rate of Return = (net profit / initial capital) / years in test, not a CAGR
                          (165.72 % / 5.28 y = 31.38 %); Monthly Rate of Return = annual / 12 (2.62 %)
* Avg Monthly Return    = net profit / calendar months in test (165,715 / 64 = 2,589.30)
* Select Gross Profit/Loss: winners above avg win + 1 SD of winners and losers below avg loss - 1 SD of losers
                          are dropped. Inferred, not documented: on this data the PDF's ratios (Select GP / GP =
                          0.705, Select GL / GL = 0.651) imply cut-offs at 0.97 and 0.94 SD; the textbook
                          "3 SD from the mean trade" rule would keep ~97 % of both.
* Bars in trade         = exit bar - entry bar + 1 (entry and exit bars both counted)
* Commission            = $ per contract per side: 823 trades x 2 x $4.50 = $7,407 (PDF §08)
* Slippage              = $ per contract per *non-limit* fill: the largest winner (a TP limit exit) lost $14
                          after costs ($9 commission + $5), the largest loser (an EOD market exit) $19
                          ($9 + $10). MultiCharts does not slip limit orders.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import POINT_VALUE, Bars


@dataclass(frozen=True)
class Costs:
    commission_side: float = 0.0   # $ per contract per side
    slippage_fill: float = 0.0     # $ per contract per market/stop fill (limit fills are not slipped)
    per_trade: float = 0.0         # $ per contract per round trip (flat fee, e.g. the script's $5.20)

    def label(self) -> str:
        if self == Costs():
            return "no costs"
        bits = []
        if self.commission_side:
            bits.append(f"${self.commission_side:.2f}/contract/side commission")
        if self.slippage_fill:
            bits.append(f"${self.slippage_fill:.2f}/contract per non-limit fill slippage")
        if self.per_trade:
            bits.append(f"${self.per_trade:.2f}/contract/round-trip fee")
        return " + ".join(bits)


PURE = Costs()
MC_NATIVE = Costs(commission_side=4.50, slippage_fill=5.00)   # PDF §08: "4.5$ per Contract", "5 $ per Trade"


def pnl_table(tr: pd.DataFrame, costs: Costs = PURE, contracts=None) -> pd.DataFrame:
    """Per-trade gross/cost/net P&L in $ for ``contracts`` (default: the trade list's own)."""
    q = tr["contracts"].to_numpy(float) if contracts is None else np.asarray(contracts, float)
    out = tr.copy()
    out["contracts"] = q
    out["gross"] = tr["pts"].to_numpy(float) * POINT_VALUE * q
    out["commission"] = 2.0 * costs.commission_side * q
    out["slippage"] = costs.slippage_fill * tr["n_slip"].to_numpy(float) * q
    out["fee"] = costs.per_trade * q
    out["net"] = out["gross"] - out["commission"] - out["slippage"] - out["fee"]
    return out


# ----------------------------------------------------------------------------- equity

def _drawdown(eq: np.ndarray, capital: float) -> tuple[float, float]:
    """Max drawdown ($) and max drawdown as a fraction of the running peak (capital included)."""
    e = capital + np.r_[0.0, eq]
    peak = np.maximum.accumulate(e)
    dd = peak - e
    with np.errstate(invalid="ignore", divide="ignore"):
        pct = np.where(peak > 0, dd / peak, 0.0)
    return float(dd.max()), float(pct.max())


def bar_equity(bars: Bars, pt: pd.DataFrame, with_close: bool = False):
    """Bar-by-bar equity high and low ($, closed + open) from the first entry to the last exit.

    Open P&L uses each bar's high/low while in the trade. On the exit bar only the part of the bar before
    the fill counts, following MultiCharts' O-H-L-C path rule. Costs are booked at the exit.
    Returns (bar index, equity high, equity low[, equity at the bar close]).
    """
    if len(pt) == 0:
        e = np.array([])
        return (np.array([], int), e, e, e) if with_close else (np.array([], int), e, e)
    pt = pt.sort_values("i_out")
    b0, b1 = int(pt["i_in"].min()), int(pt["i_out"].max())
    idx = np.arange(b0, b1 + 1)
    closed = np.zeros(len(idx))
    net = pt["net"].to_numpy(float)
    i_out = pt["i_out"].to_numpy(int)
    # closed equity steps up at each exit bar
    np.add.at(closed, i_out - b0, net)
    closed = np.cumsum(closed)
    hi = closed.copy()
    lo = closed.copy()
    cl = closed.copy()
    o, h, l, c, adj = bars.o, bars.h, bars.l, bars.c, bars.adj
    for r in pt.itertuples(index=False):
        e, x, s, q = int(r.i_in), int(r.i_out), int(r.side), float(r.contracts)
        pin = r.px_in + adj[e]                      # adjusted entry price
        before = closed[e - b0]
        k = np.arange(e + 1, x)                     # bars fully inside the trade
        if len(k):
            a = s * (h[k] - pin)
            b = s * (l[k] - pin)
            hi[k - b0] = before + q * POINT_VALUE * np.maximum(a, b)
            lo[k - b0] = before + q * POINT_VALUE * np.minimum(a, b)
            cl[k - b0] = before + q * POINT_VALUE * s * (c[k] - pin)
        # exit bar: price range traded before the fill
        px = r.px_out + adj[x]
        if r.reason == "EOD":
            pmin, pmax = l[x], h[x]
        elif px == o[x]:
            pmin = pmax = o[x]
        else:
            high_first = (h[x] - o[x]) < (o[x] - l[x])
            if px > o[x]:
                pmin, pmax = (o[x], px) if high_first else (l[x], px)
            else:
                pmin, pmax = (px, o[x]) if not high_first else (px, h[x])
        a, b = s * (pmax - pin), s * (pmin - pin)
        hi[x - b0] = max(hi[x - b0], before + q * POINT_VALUE * max(a, b))
        lo[x - b0] = min(lo[x - b0], before + q * POINT_VALUE * min(a, b))
    return (idx, hi, lo, cl) if with_close else (idx, hi, lo)


def strategy_drawdown(bars: Bars, pt: pd.DataFrame, capital: float) -> tuple[float, float]:
    """MultiCharts 'Max Strategy Drawdown': largest fall from an equity high to a later equity low."""
    _, hi, lo = bar_equity(bars, pt)
    if len(hi) == 0:
        return 0.0, 0.0
    peak = capital + np.maximum.accumulate(np.r_[0.0, hi])[1:]
    peak = np.maximum(peak, capital)
    dd = peak - (capital + lo)
    return float(dd.max()), float((dd / peak).max())


# ----------------------------------------------------------------------------- summary

def _runs(x: np.ndarray) -> tuple[int, int, float, float]:
    """Max/avg consecutive winners and losers (even trades break both runs)."""
    runs = {1: [], -1: []}
    cur, n = 0, 0
    for v in np.sign(x):
        if v == cur and v != 0:
            n += 1
        else:
            if cur != 0:
                runs[cur].append(n)
            cur, n = v, 1
    if cur != 0:
        runs[cur].append(n)
    w, lo = runs[1] or [0], runs[-1] or [0]
    return int(max(w)), int(max(lo)), float(np.mean(w)), float(np.mean(lo))


def months_between(start, end) -> int:
    s, e = pd.Timestamp(start), pd.Timestamp(end) - pd.Timedelta(days=1)
    return (e.year - s.year) * 12 + e.month - s.month + 1


def summary(bars: Bars, pt: pd.DataFrame, start, end, capital: float = 100_000.0,
            select_k: float = 1.0) -> dict:
    """The 'Strategy Performance Summary' and 'Total Trade Analysis' of MultiCharts, for the trades in ``pt``.

    ``start``/``end`` bound the test period (years for the annual rate of return, months for the monthly
    statistics).
    """
    pt = pt.sort_values("i_out")
    net = pt["net"].to_numpy(float)
    n = len(net)
    win, loss = net[net > 0], net[net < 0]
    nw, nl = len(win), len(loss)
    gp, gl = win.sum(), loss.sum()
    aw = win.mean() if nw else 0.0
    al = loss.mean() if nl else 0.0
    agp = (nw - np.sqrt(nw)) * aw
    agl = (nl + np.sqrt(nl)) * al
    mu = net.mean()
    sgp = win[win <= aw + select_k * win.std(ddof=1)].sum() if nw > 1 else gp
    sgl = loss[loss >= al - select_k * loss.std(ddof=1)].sum() if nl > 1 else gl
    cc_dd, cc_pct = _drawdown(np.cumsum(net), capital)
    st_dd, st_pct = strategy_drawdown(bars, pt, capital)
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    years = (e - s).days / 365.25
    nmonths = months_between(s, e)
    mon = pt.groupby(pt["t_out"].dt.tz_localize(None).dt.to_period("M"))["net"].sum()
    mon = mon.reindex(pd.period_range(s, e - pd.Timedelta(days=1), freq="M"), fill_value=0.0)
    bars_all = pt["bars"].to_numpy(float) + 1.0
    gaps = np.r_[np.nan, pt["i_in"].to_numpy()[1:] - pt["i_out"].to_numpy()[:-1]]
    mw, ml, avw, avl = _runs(net)
    i_first = bars.index_at(s)
    i_last = max(bars.index_at(e) - 1, 0)
    bh = (bars.c[i_last] - bars.c[i_first]) * POINT_VALUE                  # 1 NQ held, roll-adjusted
    bh_pct = capital * (bars.c[i_last] / bars.c[i_first] - 1.0)             # capital x return, back-adjusted
    ret_on_ic = net.sum() / capital
    return {
        "Net Profit": net.sum(),
        "Gross Profit": gp,
        "Gross Loss": gl,
        "Adjusted Net Profit": agp + agl,
        "Adjusted Gross Profit": agp,
        "Adjusted Gross Loss": agl,
        "Select Net Profit": sgp + sgl,
        "Select Gross Profit": sgp,
        "Select Gross Loss": sgl,
        "Account Size Required": cc_dd,
        "Return on Account": net.sum() / cc_dd if cc_dd else np.nan,
        "Return on Initial Capital": ret_on_ic,
        "Max Strategy Drawdown": -st_dd,
        "Max Strategy Drawdown (%)": -st_pct,
        "Max Close To Close Drawdown": -cc_dd,
        "Max Close To Close Drawdown (%)": -cc_pct,
        "Return on Max Strategy Drawdown": net.sum() / st_dd if st_dd else np.nan,
        "Profit Factor": gp / -gl if gl else np.inf,
        "Adjusted Profit Factor": agp / -agl if agl else np.inf,
        "Select Profit Factor": sgp / -sgl if sgl else np.inf,
        "Max # Contracts Held": float(pt["contracts"].max()) if n else 0.0,
        "Slippage Paid": pt["slippage"].sum(),
        "Commission Paid": pt["commission"].sum() + pt["fee"].sum(),
        "Annual Rate of Return": ret_on_ic / years if years > 0 else np.nan,
        "Monthly Rate of Return": ret_on_ic / years / 12 if years > 0 else np.nan,
        "Buy & Hold Return": bh_pct,
        "Buy & Hold (1 NQ held)": bh,
        "Avg Monthly Return": net.sum() / nmonths,
        "Monthly Return StDev": float(mon.std(ddof=1)),
        "Sharpe (monthly x sqrt 12)": float(mon.mean() / mon.std(ddof=1) * np.sqrt(12)) if mon.std() > 0 else np.nan,
        "Total # of Trades": n,
        "Percent Profitable": nw / n if n else np.nan,
        # --- Total Trade Analysis ---
        "Number Winning Trades": nw,
        "Number Losing Trades": nl,
        "Number Even Trades": int(n - nw - nl),
        "Avg Trade": mu,
        "Average Winning Trade": aw,
        "Average Losing Trade": al,
        "Ratio Avg Win / Avg Loss": aw / -al if al else np.nan,
        "Largest Winning Trade": win.max() if nw else 0.0,
        "Largest Losing Trade": loss.min() if nl else 0.0,
        "Avg # Bars in All Trades": bars_all.mean(),
        "Avg # Bars in Winning Trades": bars_all[net > 0].mean() if nw else np.nan,
        "Avg # Bars in Losing Trades": bars_all[net < 0].mean() if nl else np.nan,
        "Avg # Bars Between All Trades": np.nanmean(gaps) if n > 1 else np.nan,
        "Avg # Bars Before Winning Trades": np.nanmean(gaps[net > 0]) if nw else np.nan,
        "Avg # Bars Before Losing Trades": np.nanmean(gaps[net < 0]) if nl else np.nan,
        "Max Consecutive Winners": mw,
        "Max Consecutive Losers": ml,
        "Avg Consecutive Winners": avw,
        "Avg Consecutive Losers": avl,
        "Years": years,
        "Months": nmonths,
    }


MONEY = {"Net Profit", "Gross Profit", "Gross Loss", "Adjusted Net Profit", "Adjusted Gross Profit",
         "Adjusted Gross Loss", "Select Net Profit", "Select Gross Profit", "Select Gross Loss",
         "Account Size Required", "Max Strategy Drawdown", "Max Close To Close Drawdown", "Slippage Paid",
         "Commission Paid", "Buy & Hold Return", "Buy & Hold (1 NQ held)", "Avg Monthly Return", "Monthly Return StDev",
         "Avg Trade",
         "Average Winning Trade", "Average Losing Trade", "Largest Winning Trade", "Largest Losing Trade"}
PCT = {"Return on Account", "Return on Initial Capital", "Max Strategy Drawdown (%)",
       "Max Close To Close Drawdown (%)", "Annual Rate of Return", "Monthly Rate of Return", "Percent Profitable"}


def fmt(key: str, v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n/a"
    if key in MONEY:
        return f"(${-v:,.2f})" if v < 0 else f"${v:,.2f}"
    if key in PCT:
        return f"({-100 * v:.2f}%)" if v < 0 else f"{100 * v:.2f}%"
    if isinstance(v, (int, np.integer)):
        return f"{v:,d}"
    return f"{v:,.2f}"


def daily_pnl(pt: pd.DataFrame, days: pd.DatetimeIndex, col: str = "net") -> pd.Series:
    """Net P&L per trading day (booked on the exit's exchange date), zero on days without a closed trade."""
    d = pt.groupby(pt["t_out"].dt.tz_localize(None).dt.normalize())[col].sum()
    return d.reindex(days, fill_value=0.0)


def trading_days(bars: Bars, start, end) -> pd.DatetimeIndex:
    """Exchange dates with a regular-hours session in [start, end)."""
    from .data import rth_daily

    d = rth_daily(bars)
    idx = pd.to_datetime(d.index.astype(str))
    return idx[(idx >= pd.Timestamp(start)) & (idx < pd.Timestamp(end))]
