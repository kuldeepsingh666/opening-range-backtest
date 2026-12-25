"""Re-make the IVB model on the NQ5 data and compare it with the two IVB PDFs and the companion video.

    python3 reproduce.py        ->  reports/01_reproduction.md, reports/trades_*.csv, reports/figs/*.png
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ivb import metrics as M
from ivb import plots as P
from ivb.data import load_bars
from ivb.report import PDF_BASE, VIDEO, money, num, pct, rows_table
from ivb.strategy import Params, run

OUT = Path(__file__).resolve().parent / "reports"
FIG = OUT / "figs"
START = "2021-01-01"      # the PDFs' backtest start (the gap before 2021-09-12 is filled by fetch_gap.py)
PDF_END = "2026-04-16"    # end of the PDFs' backtest range
VIDEO_END = "2026-05-23"  # last session before the video (uploaded 2026-05-25)
DATA_END = "2026-09-10"   # NQ5 ends 2026-09-09
H_SPLIT = "2023-05-25"    # the video's split into halves
CAP = 100_000.0

AS_CODED = Params()                       # PDF 2 source as published; delta = 1-minute tick rule (see ivb/data.py)
DELTA_OFF = Params(delta="off")           # the video's delta-free base


def window(pt: pd.DataFrame, a, b) -> pd.DataFrame:
    return pt[(pt["day"] >= pd.Timestamp(a)) & (pt["day"] < pd.Timestamp(b))]


def summarize(bars, pt, a, b) -> dict:
    return M.summary(bars, window(pt, a, b), a, b, capital=CAP)


COMPARE_KEYS = [
    "Total # of Trades", "Net Profit", "Gross Profit", "Gross Loss", "Profit Factor", "Adjusted Profit Factor",
    "Select Profit Factor", "Percent Profitable", "Avg Trade", "Average Winning Trade", "Average Losing Trade",
    "Ratio Avg Win / Avg Loss", "Largest Winning Trade", "Largest Losing Trade", "Max Strategy Drawdown",
    "Max Close To Close Drawdown", "Return on Max Strategy Drawdown", "Annual Rate of Return",
    "Avg Monthly Return", "Monthly Return StDev", "Sharpe (monthly x sqrt 12)", "Avg # Bars in All Trades",
    "Avg # Bars in Winning Trades", "Avg # Bars in Losing Trades", "Avg # Bars Between All Trades",
    "Max Consecutive Winners", "Max Consecutive Losers", "Avg Consecutive Winners", "Avg Consecutive Losers",
]

MC_ORDER = [
    "Net Profit", "Gross Profit", "Gross Loss", "Adjusted Net Profit", "Adjusted Gross Profit",
    "Adjusted Gross Loss", "Select Net Profit", "Select Gross Profit", "Select Gross Loss",
    "Account Size Required", "Return on Account", "Return on Initial Capital", "Max Strategy Drawdown",
    "Max Strategy Drawdown (%)", "Max Close To Close Drawdown", "Max Close To Close Drawdown (%)",
    "Return on Max Strategy Drawdown", "Profit Factor", "Adjusted Profit Factor", "Select Profit Factor",
    "Max # Contracts Held", "Slippage Paid", "Commission Paid", "Annual Rate of Return", "Monthly Rate of Return",
    "Buy & Hold Return", "Avg Monthly Return", "Monthly Return StDev", "Total # of Trades", "Percent Profitable",
]
TTA_ORDER = [
    "Total # of Trades", "Number Winning Trades", "Number Losing Trades", "Number Even Trades",
    "Percent Profitable", "Avg Trade", "Average Winning Trade", "Average Losing Trade", "Ratio Avg Win / Avg Loss",
    "Largest Winning Trade", "Largest Losing Trade", "Avg # Bars in All Trades", "Avg # Bars in Winning Trades",
    "Avg # Bars in Losing Trades", "Avg # Bars Between All Trades", "Avg # Bars Before Winning Trades",
    "Avg # Bars Before Losing Trades", "Max Consecutive Winners", "Max Consecutive Losers",
    "Avg Consecutive Winners", "Avg Consecutive Losers",
]


def per_year(s: dict, key: str) -> float:
    return s[key] / s["Years"]


def daily_equity(bars, pt):
    idx, hi, lo, cl = M.bar_equity(bars, pt, with_close=True)
    d = pd.DataFrame({"hi": hi, "lo": lo, "cl": cl}, index=bars.t[idx].tz_localize(None).normalize())
    g = d.groupby(level=0).agg(hi=("hi", "max"), lo=("lo", "min"), cl=("cl", "last"))
    return g.index.to_numpy(), g["cl"].to_numpy(), g["hi"].to_numpy(), g["lo"].to_numpy()


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    bars = load_bars(5)
    res = {name: run(bars, p, START, DATA_END) for name, p in
           {"as_coded": AS_CODED, "as_coded_1s": Params(delta="tick1s"), "delta_off": DELTA_OFF}.items()}
    pts = {k: M.pnl_table(r.trades, M.PURE) for k, r in res.items()}
    for k, r in res.items():
        if k == "as_coded_1s":
            continue
        cols = ["day", "t_in", "t_out", "side", "px_in", "px_out", "reason", "orb_high", "orb_low", "sl", "tp",
                "risk_pts", "pts", "bars", "delta_sig"]
        out = pts[k][cols + ["gross"]].copy()
        out["t_in"] = out["t_in"].dt.strftime("%Y-%m-%d %H:%M")
        out["t_out"] = out["t_out"].dt.strftime("%Y-%m-%d %H:%M")
        out.to_csv(OUT / f"trades_{k}.csv", index=False, float_format="%.2f")

    s_pdf = {k: summarize(bars, pt, START, PDF_END) for k, pt in pts.items()}

    # ------------------------------------------------------------------ headline comparison
    rows = []
    for key in COMPARE_KEYS:
        rows.append([key, M.fmt(key, PDF_BASE.get(key))] + [M.fmt(key, s_pdf[k][key]) for k in
                                                              ("as_coded", "as_coded_1s", "delta_off")])
    rows.insert(1, ["Trades per year", num(PDF_BASE["Total # of Trades"] / PDF_BASE["Years"], 1)] +
                [num(per_year(s_pdf[k], "Total # of Trades"), 1) for k in ("as_coded", "as_coded_1s", "delta_off")])
    rows.insert(3, ["Net Profit per year", money(PDF_BASE["Net Profit"] / PDF_BASE["Years"])] +
                [money(per_year(s_pdf[k], "Net Profit")) for k in ("as_coded", "as_coded_1s", "delta_off")])
    compare_tbl = rows_table(rows, ["", "PDF (MultiCharts, 2021-01-01 → 2026-04-16)",
                                    "this port, as coded, 1-min tick delta (same window)",
                                    "as coded, 1-s tick delta", "delta off"])

    # ------------------------------------------------------------------ full MultiCharts summary, as coded
    sa = s_pdf["as_coded"]
    mc_tbl = rows_table([[k, M.fmt(k, sa[k]), M.fmt(k, PDF_BASE.get(k))] for k in MC_ORDER],
                        ["Strategy Performance Summary", "this port (as coded)", "PDF"])
    tta_tbl = rows_table([[k, M.fmt(k, sa[k]), M.fmt(k, PDF_BASE.get(k))] for k in TTA_ORDER],
                         ["Total Trade Analysis", "this port (as coded)", "PDF"])

    # ------------------------------------------------------------------ figures
    for k, label in [("as_coded", "as coded"), ("delta_off", "delta off")]:
        pt = window(pts[k], START, PDF_END)
        t, cl, hi, lo = daily_equity(bars, pt)
        P.equity_detailed(t, cl, hi, lo, FIG / f"equity_detailed_{k}.png",
                          f"Equity curve detailed, IVB {label}, 1 NQ, no costs, $100k start")
        ce = pt.sort_values("i_out")
        P.runup_drawdown(ce["t_out"].dt.tz_localize(None).to_numpy(), np.cumsum(ce["net"].to_numpy()),
                         FIG / f"runup_drawdown_{k}.png", f"Closed-trade run-up and drawdown, IVB {label}")
    full = pts["as_coded"]
    t, cl, hi, lo = daily_equity(bars, full)
    P.equity_detailed(t, cl, hi, lo, FIG / "equity_detailed_as_coded_all.png",
                      "Equity curve, IVB as coded, all NQ5 data (after 2026-04-16 is beyond the PDF)")

    # ------------------------------------------------------------------ largest trades
    tops = []
    for k in ("as_coded",):
        pt = window(pts[k], START, PDF_END)
        for lab, sub in [("largest winner", pt.nlargest(3, "net")), ("largest loser", pt.nsmallest(3, "net"))]:
            for r in sub.itertuples():
                tops.append([lab, r.t_in.strftime("%Y-%m-%d %H:%M"), r.t_out.strftime("%Y-%m-%d %H:%M"),
                             r.reason, num(r.risk_pts), money(r.net)])
    tops_tbl = rows_table(tops, ["", "entry (CT)", "exit (CT)", "exit", "stop dist (pts)", "P&L"])

    # ------------------------------------------------------------------ video comparison
    vrows = []
    specs = [
        ("full run to the video, delta on", START, VIDEO_END, "as_coded", VIDEO["full, delta on"]),
        ("full run to the video, delta off", START, VIDEO_END, "delta_off", VIDEO["full, delta off"]),
        ("1st half 2021-01-01 → 2023-05-24, delta off", START, H_SPLIT, "delta_off", VIDEO["H1 delta off"]),
        ("1st half, delta on", START, H_SPLIT, "as_coded", VIDEO["H1 delta on"]),
        ("2nd half 2023-05-25 → 2026-05-22, delta off", H_SPLIT, VIDEO_END, "delta_off", VIDEO["H2 delta off"]),
        ("2nd half, delta on", H_SPLIT, VIDEO_END, "as_coded", {}),
    ]
    for lab, a, b, k, v in specs:
        s = summarize(bars, pts[k], a, b)
        vrows.append([lab, s["Total # of Trades"], money(s["Net Profit"]), money(-s["Max Strategy Drawdown"]),
                      num(s["Return on Max Strategy Drawdown"]), num(s["Profit Factor"]),
                      money(v["net"]) if "net" in v else "–", money(v["max_dd"]) if "max_dd" in v else "–",
                      num(v["ratio"], 1) if "ratio" in v else "–"])
    video_tbl = rows_table(vrows, ["window", "trades", "net", "max strategy DD", "net / DD", "PF",
                                   "video net", "video DD", "video net / DD"])

    # ------------------------------------------------------------------ variants
    variants = [
        ("as coded: delta = 1-minute tick rule ≥ 200", AS_CODED),
        ("delta = 1-second tick rule ≥ 200", Params(delta="tick1s")),
        ("delta = 1-minute close-location x volume ≥ 200", Params(delta="clv1m")),
        ("delta off (video's base)", DELTA_OFF),
        ("as coded + 1-minute bar magnifier", Params(intrabar="m1")),
        ("as coded, limits must trade 1 tick through", Params(limit_through_ticks=1)),
        ("PDF 1's description: buy stop at ORB high, no delta", Params(entry="stop", delta="off")),
        ("video: long + mirrored short", Params(side="both")),
        ("video: short leg only", Params(side="short")),
        ("video: long only when prior close > 50-day SMA", Params(trend="sma50")),
        ("chart in New York time (ORB 08:30-09:00 ET), delta off", None),
    ]
    vr = []
    for lab, p in variants:
        if p is None:
            import dataclasses
            b2 = dataclasses.replace(bars, t=bars.t.tz_convert("America/New_York"))
            tt = b2.t
            b2 = dataclasses.replace(b2, ymd=(tt.year * 10000 + tt.month * 100 + tt.day).to_numpy(),
                                     hhmm=(tt.hour * 100 + tt.minute).to_numpy())
            tr = run(b2, DELTA_OFF, START, PDF_END).trades
            bb = b2
        else:
            tr = run(bars, p, START, PDF_END).trades
            bb = bars
        pt = M.pnl_table(tr)
        s = M.summary(bb, window(pt, START, PDF_END), START, PDF_END, capital=CAP)
        vr.append([lab, s["Total # of Trades"], money(s["Net Profit"]), pct(s["Percent Profitable"], 1),
                   num(s["Profit Factor"]), money(s["Avg Trade"]), money(s["Largest Winning Trade"]),
                   money(s["Largest Losing Trade"]), money(-s["Max Strategy Drawdown"]),
                   num(s["Return on Max Strategy Drawdown"])])
    var_tbl = rows_table(vr, ["variant (2021-01-01 → 2026-04-16)", "trades", "net", "win", "PF", "avg trade",
                              "largest win", "largest loss", "max strat DD", "net / DD"])

    # ------------------------------------------------------------------ by year and after the PDF
    yr = []
    for k in ("as_coded", "delta_off"):
        pt = pts[k]
        for y, g in pt.groupby(pt["day"].dt.year):
            x = g["net"].to_numpy()
            yr.append([k.replace("_", " "), y, len(x), money(x.sum()), pct((x > 0).mean(), 1),
                       num(x[x > 0].sum() / -x[x < 0].sum()), money(x.mean()), num(g["risk_pts"].mean(), 0)])
    yr_tbl = rows_table(yr, ["", "year", "trades", "net", "win", "PF", "avg trade", "avg stop (pts)"])
    oos = []
    for lab, a, b in [("after the PDF: 2026-04-16 → 2026-09-09", PDF_END, DATA_END),
                      ("after the video: 2026-05-26 → 2026-09-09", "2026-05-26", DATA_END)]:
        for k in ("as_coded", "delta_off"):
            s = summarize(bars, pts[k], a, b)
            oos.append([lab, k.replace("_", " "), s["Total # of Trades"], money(s["Net Profit"]),
                        pct(s["Percent Profitable"], 1), num(s["Profit Factor"]), money(s["Avg Trade"]),
                        money(-s["Max Strategy Drawdown"])])
    oos_tbl = rows_table(oos, ["window", "", "trades", "net", "win", "PF", "avg trade", "max strat DD"])

    # delta proxy x threshold: how far the proxy choice alone moves the published statistics
    sens = []
    for d in ("tick1m", "tick1s", "clv1m"):
        for thr in (200, 600, 1000):
            pt = M.pnl_table(run(bars, Params(delta=d, delta_threshold=thr), START, PDF_END).trades)
            ss = M.summary(bars, pt, START, PDF_END, capital=CAP)
            sens.append([f"{d} ≥ {thr}" + (" (as coded)" if (d, thr) == ("tick1m", 200) else ""),
                         ss["Total # of Trades"], money(ss["Net Profit"]), pct(ss["Percent Profitable"]),
                         num(ss["Profit Factor"]), money(-ss["Max Strategy Drawdown"]),
                         money(-ss["Max Close To Close Drawdown"]), ss["Max Consecutive Losers"]])
    s_off = s_pdf["delta_off"]
    sens.append(["delta off", s_off["Total # of Trades"], money(s_off["Net Profit"]), pct(s_off["Percent Profitable"]),
                 num(s_off["Profit Factor"]), money(-s_off["Max Strategy Drawdown"]),
                 money(-s_off["Max Close To Close Drawdown"]), s_off["Max Consecutive Losers"]])
    sens.append(["**PDF (MultiCharts)**", 823, "$165,715", "58.32%", "1.31", "$25,295", "$22,215", 5])
    sens_tbl = rows_table(sens, ["delta proxy and threshold", "trades", "net", "win", "PF", "max strat DD",
                                 "max close-to-close DD", "max losing streak"])
    sens_tbl = "\n".join("   " + line for line in sens_tbl.splitlines())      # it sits inside a list item

    fb = int(res["as_coded"].trades["delta_fallback"].sum())
    n14 = int((res["as_coded"].trades["t_in"].dt.hour * 100 + res["as_coded"].trades["t_in"].dt.minute == 1400).sum())
    eod_evening = int(((res["as_coded"].trades["reason"] == "EOD") &
                       (res["as_coded"].trades["t_out"].dt.hour >= 17)).sum())

    text = open(Path(__file__).resolve().parent / "reports" / "_01_template.md").read()
    body = text.format(compare_tbl=compare_tbl, mc_tbl=mc_tbl, tta_tbl=tta_tbl, tops_tbl=tops_tbl, sens_tbl=sens_tbl,
                       video_tbl=video_tbl, var_tbl=var_tbl, yr_tbl=yr_tbl, oos_tbl=oos_tbl, fallback=fb,
                       n14=n14, eod_evening=eod_evening)
    (OUT / "01_reproduction.md").write_text(body)
    print(body)


if __name__ == "__main__":
    main()
