"""Does volatility-targeted sizing improve the IVB model?  ->  reports/03_vol_sizing.md, reports/figs/vol_*.png

The protocol (windows, primary schemes, tests, verdict rules) is fixed in PROTOCOL below and was written before
any sizing result was computed. Same trades for every scheme; only the number of contracts changes.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ivb import metrics as M
from ivb import plots as P
from ivb import sizing as S
from ivb import voleval as V
from ivb.data import POINT_VALUE, load_bars
from ivb.report import VIDEO, money, num, pct, rows_table
from ivb.strategy import Params, run

OUT = Path(__file__).resolve().parent / "reports"
FIG = OUT / "figs"

EVAL_START = "2021-12-01"   # pre-registered: ~55 sessions of warm-up after NQ5's first bar (2021-09-12)
EXT_START = "2021-01-04"    # extended: the video's own first half, now that fetch_gap.py filled 2020-10 → 2021-09
RUN_START = "2020-10-01"    # the strategy and the estimators run from here (warm-up only before EXT_START)
H_SPLIT = "2023-05-25"      # the video's split
VIDEO_END = "2026-05-23"
HOLD_START = "2026-05-26"   # first session after the video was published
DATA_END = "2026-09-10"


def windows_from(start: str) -> dict:
    return {"H1": (start, H_SPLIT), "H2": (H_SPLIT, VIDEO_END), "H1+H2": (start, VIDEO_END),
            "holdout": (HOLD_START, DATA_END), "all": (start, DATA_END)}


WINDOWS = windows_from(EVAL_START)
SETS = {"pre-registered (H1 from 2021-12-01)": EVAL_START, "extended (H1 from 2021-01-04, the video's split)": EXT_START}
PRIMARY = ["risk", "ewma20", "mm_var"]
SECONDARY = ["ewma10", "ewma40", "ewma60", "ewma90", "rv5m5", "rv5m15", "rv5m25", "rv5m40", "rv5m60",
             "mm_vol", "mm_var22", "mm_exp", "mm_cap1", "mm_cap1.5", "strat20", "strat60", "risk_cap1.5",
             "risk_cap2"]
PROTOCOL = """\
**Fixed before any sizing result was computed.**

- Trades: the video's delta-free base (primary; the video applies its sizing to it) and the model as coded
  (replication). Every scheme trades exactly the same trades; only the contract count changes.
- Evaluation set: trades signalled 2021-12-01 → 2026-09-09 (the first ~55 sessions warm up the estimators).
  Windows: **H1** 2021-12-01 → 2023-05-24 and **H2** 2023-05-25 → 2026-05-22 (the video's split; our H1 starts
  later because NQ5 does), **holdout** 2026-05-26 → 2026-09-09 (after the video: nothing here was chosen on it).
- Primary schemes: `risk` (the video's constant dollar risk), `ewma20` (Harvey et al.'s baseline), `mm_var`
  (Moreira–Muir's baseline). All others are secondary and carry no verdict.
- Weights are fractional NQ contracts, scaled to a mean of 1 contract over H1+H2 (same average bet as the
  fixed model). No costs in the primary tests; MultiCharts-native costs are shown alongside.
- Tests, each scheme against `fixed`:
  - **T1 (the video's test):** net profit ÷ max strategy drawdown higher in H1 *and* in H2.
  - **T2 (both papers' Sharpe claim):** daily Sharpe higher on H1+H2 with paired 20-session block-bootstrap
    p < 0.10, *and* higher in H1 and in H2 separately.
  - **T3 (Harvey et al.'s tail claim):** 5 % mean shortfall of 21-session P&L (10 %-vol units) less severe in H1
    *and* in H2.
  - **T4 (Moreira–Muir's alpha):** intercept of the managed daily P&L on the fixed daily P&L > 0 with
    Newey–West t > 2 on H1+H2.
- Verdict: a scheme "improves risk-adjusted return" if T2 passes, and "improves drawdowns and tails" if T1 and T3
  pass. The holdout (≈40 trades) is reported, not tested.
"""


def window(df: pd.DataFrame, a, b) -> pd.DataFrame:
    return df[(df["day"] >= pd.Timestamp(a)) & (df["day"] < pd.Timestamp(b))]


def evaluate(bars, tr: pd.DataFrame, weights: dict[str, np.ndarray], days_all: pd.DatetimeIndex,
             costs: M.Costs = M.PURE, windows: dict | None = None) -> dict:
    """Per scheme and window: $ stats at mean-1 contracts, Harvey stats, MM alpha, bootstrap vs fixed."""
    windows = windows or WINDOWS
    out = {}
    fixed_daily = {}
    for name, w in weights.items():
        pt = M.pnl_table(tr, costs, contracts=w)
        res = {}
        for wn, (a, b) in windows.items():
            sub = window(pt, a, b)
            days = days_all[(days_all >= pd.Timestamp(a)) & (days_all < pd.Timestamp(b))]
            dly = M.daily_pnl(sub, days)
            st_dd, _ = M.strategy_drawdown(bars, sub, 100_000.0)
            net = sub["net"].sum()
            h = V.harvey_stats(dly) if len(dly) > 300 else {"Sharpe": V.sharpe(dly.to_numpy())}
            res[wn] = {"net": net, "dd": st_dd, "net/dd": net / st_dd if st_dd else np.nan,
                       "cc_dd": V.max_dd(sub.sort_values("i_out")["net"].to_numpy()),
                       "pf": sub["net"][sub["net"] > 0].sum() / -sub["net"][sub["net"] < 0].sum(),
                       "trades": len(sub), "mean_w": sub["contracts"].mean(), "daily": dly, **h}
            if name == "fixed":
                fixed_daily[wn] = dly
        out[name] = res
    for name in weights:
        for wn in ("H1", "H2", "H1+H2", "all"):
            y, x = out[name][wn]["daily"], fixed_daily[wn]
            if name == "fixed":
                out[name][wn].update({"dSharpe": 0.0, "p": np.nan, "alpha_t": np.nan, "appraisal": np.nan})
                continue
            d, p = V.block_bootstrap_sharpe_diff(y.to_numpy(), x.to_numpy())
            mm = V.mm_alpha(y, x)
            out[name][wn].update({"dSharpe": d, "p": p, "alpha_t": mm["t_alpha"], "appraisal": mm["appraisal"],
                                  "beta": mm["beta"], "alpha_ann": mm["alpha_ann"]})
    return out


def verdict(ev: dict, name: str) -> dict:
    f, s = ev["fixed"], ev[name]
    t1 = s["H1"]["net/dd"] > f["H1"]["net/dd"] and s["H2"]["net/dd"] > f["H2"]["net/dd"]
    t2 = (s["H1+H2"]["dSharpe"] > 0 and s["H1+H2"]["p"] < 0.10 and s["H1"]["Sharpe"] > f["H1"]["Sharpe"]
          and s["H2"]["Sharpe"] > f["H2"]["Sharpe"])
    t3 = s["H1"]["left 5%"] > f["H1"]["left 5%"] and s["H2"]["left 5%"] > f["H2"]["left 5%"]
    t4 = s["H1+H2"]["alpha_t"] > 2
    return {"T1": t1, "T2": t2, "T3": t3, "T4": t4}


def yes(b: bool) -> str:
    return "pass" if b else "fail"


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    bars = load_bars(5)
    days_all = M.trading_days(bars, EXT_START, DATA_END)
    results = {}
    runs = {}
    for base_name, p in [("delta off (video's base)", Params(delta="off")), ("as coded", Params())]:
        tr_all = run(bars, p, RUN_START, DATA_END).trades
        pnl1 = M.daily_pnl(M.pnl_table(tr_all), M.trading_days(bars, RUN_START, DATA_END))
        runs[base_name] = (tr_all, pnl1)
    for set_name, start in SETS.items():
        results[set_name] = {}
        for base_name, (tr_all, pnl1) in runs.items():
            results[set_name][base_name] = weigh_and_evaluate(bars, tr_all, pnl1, start, days_all)
    render(bars, results, runs)


def weigh_and_evaluate(bars, tr_all, pnl1, start, days_all):
    if True:
        wins = windows_from(start)
        tr = window(tr_all, start, DATA_END).reset_index(drop=True)
        sz = S.Sizer(bars, tr, daily_pnl_per_contract=pnl1)
        ref = (tr["day"] >= pd.Timestamp(start)) & (tr["day"] < pd.Timestamp(VIDEO_END))
        ref = ref.to_numpy()
        raw = {k: sz.weights(k) for k in ["fixed", *PRIMARY, *[s for s in SECONDARY if "_cap" not in s]]}
        W = {k: S.normalise(v, ref) for k, v in raw.items()}
        for base_s, cap in [("mm_var", 1.0), ("mm_var", 1.5), ("risk", 1.5), ("risk", 2.0)]:
            name = f"{'mm' if base_s == 'mm_var' else 'risk'}_cap{cap:g}"
            W[name] = S.normalise(S.capped(W[base_s], cap), ref)
        order = ["fixed", *PRIMARY, *SECONDARY]
        W = {k: W[k] for k in order}
        bad = {k: int((~np.isfinite(v)).sum()) for k, v in W.items() if (~np.isfinite(v)).any()}
        if bad:
            raise RuntimeError(f"non-finite weights: {bad}")
        ev = evaluate(bars, tr, W, days_all, windows=wins)
        ev_cost = evaluate(bars, tr, {k: W[k] for k in ["fixed", *PRIMARY, "risk_cap1.5", "risk_cap2"]}, days_all,
                           M.MC_NATIVE, windows=wins)
        return tr, W, ev, ev_cost, sz


def render(bars, results, runs) -> None:
    L = []
    w = L.append
    for set_name, per_base in results.items():
        start = SETS[set_name]
        w(f"\n## {set_name[0].upper() + set_name[1:]}\n")
        render_set(per_base, start, w)
    finish(bars, results, runs, L)


def render_set(per_base, start, w) -> None:
    for base_name, (tr, W, ev, ev_cost, sz) in per_base.items():
        rows = []
        for name in ["fixed", *PRIMARY, *SECONDARY]:
            s = ev[name]
            rows.append([name, money(s["H1+H2"]["net"]), money(s["H1+H2"]["dd"]), num(s["H1+H2"]["net/dd"]),
                         num(s["H1"]["net/dd"]), num(s["H2"]["net/dd"]), num(s["H1+H2"]["Sharpe"]),
                         "–" if name == "fixed" else f"{s['H1+H2']['dSharpe']:+.2f} ({s['H1+H2']['p']:.2f})",
                         num(s["H1+H2"]["vol of vol"] * 100, 1) + "%", num(s["H1+H2"]["left 5%"] * 100, 1) + "%",
                         num(s["H1+H2"]["left 1%"] * 100, 1) + "%", num(s["H1+H2"]["right 99%"] * 100, 1) + "%",
                         "–" if name == "fixed" else num(s["H1+H2"]["alpha_t"]),
                         "–" if name == "fixed" else num(s["H1+H2"]["appraisal"])])
        w(f"\n### {base_name}: all schemes, H1+H2 ({start} → 2026-05-22), no costs, mean 1 contract\n")
        w(rows_table(rows, ["scheme", "net", "max strat DD", "net/DD", "net/DD H1", "net/DD H2", "Sharpe",
                            "ΔSharpe (p)", "vol of vol", "left 5%", "left 1%", "right 99%", "MM α t",
                            "appraisal"]))
        vr = []
        for name in [*PRIMARY, "risk_cap1.5", "risk_cap2"]:
            v = verdict(ev, name)
            vc = verdict(ev_cost, name)
            vr.append([name, yes(v["T1"]), yes(v["T2"]), yes(v["T3"]), yes(v["T4"]),
                       f"{yes(vc['T1'])}/{yes(vc['T2'])}/{yes(vc['T3'])}/{yes(vc['T4'])}"])
        w(f"\n**Tests T1-T4, {base_name}** (primary schemes vs fixed; capped variants are secondary)\n")
        w(rows_table(vr, ["scheme", "T1 net/DD both halves", "T2 Sharpe", "T3 left tail both halves",
                          "T4 MM alpha", "same with MC costs (T1/T2/T3/T4)"]))
        hr = []
        for name in ["fixed", *PRIMARY]:
            for wn in ("H1", "H2", "holdout"):
                s = ev[name][wn]
                hr.append([name, wn, s["trades"], money(s["net"]), money(s["dd"]), num(s["net/dd"]),
                           num(s["Sharpe"]), num(s["mean_w"])])
        w(f"\n**By window, {base_name}** (weights keep the H1+H2 scaling)\n")
        w(rows_table(hr, ["scheme", "window", "trades", "net", "max strat DD", "net/DD", "Sharpe",
                          "mean contracts"]))
        cr = []
        for name in ["fixed", *PRIMARY, "risk_cap1.5", "risk_cap2"]:
            s = ev_cost[name]["H1+H2"]
            cr.append([name, money(s["net"]), money(s["dd"]), num(s["net/dd"]), num(s["Sharpe"]),
                       "–" if name == "fixed" else f"{s['dSharpe']:+.2f} ({s['p']:.2f})"])
        w(f"\n**With MultiCharts-native costs ($4.50/side + $5 per non-limit fill, per contract), {base_name}, H1+H2**\n")
        w(rows_table(cr, ["scheme", "net", "max strat DD", "net/DD", "Sharpe", "ΔSharpe (p)"]))
        # weight distribution (Moreira-Muir Table V)
        wr = []
        for name in ["risk", "ewma20", "mm_var", "mm_vol", "mm_cap1.5", "rv5m15"]:
            x = W[name]
            wr.append([name] + [num(np.percentile(x, q)) for q in (1, 10, 50, 75, 90, 99)] + [num(x.max())])
        w(f"\n**Weight distribution, {base_name}** (contracts per trade, mean 1)\n")
        w(rows_table(wr, ["scheme", "P1", "P10", "P50", "P75", "P90", "P99", "max"]))

def finish(bars, results, runs, L) -> None:
    w = L.append
    # ------------------------------------------------------------------ diagnostics (extended set, delta-off base)
    ext = results["extended (H1 from 2021-01-04, the video's split)"]
    tr, W, ev, ev_cost, sz = ext["delta off (video's base)"]
    WIN = windows_from(EXT_START)
    w("\n## Diagnostics and tradable versions (extended set, delta-free base)\n")
    pt = M.pnl_table(tr)
    pt["pnl_c"] = pt["net"]
    vol20 = sz.daily_vol_dollar(20).reindex(pt["day"]).to_numpy()
    mrv = np.sqrt(sz.monthly_rv2().reindex(pt["day"]).to_numpy()) * sz._prev(sz.px).reindex(pt["day"]).to_numpy()
    diag = []
    for lab, key in [("prior-month realized vol (Moreira–Muir sort)", mrv), ("EWMA-20 daily $ vol", vol20),
                     ("stop distance (entry − ORB low)", pt["risk_pts"].to_numpy())]:
        qn = pd.qcut(pd.Series(key), 5, labels=[f"Q{i}" for i in range(1, 6)])
        g = pt.groupby(qn.to_numpy(), observed=True)
        for qq, x in g:
            m, sd = x["net"].mean(), x["net"].std(ddof=1)
            diag.append([lab, qq, len(x), money(m), money(sd), f"{m / sd ** 2 * 1e4:.2f}",
                         num((x["pts"] / x["risk_pts"]).mean(), 3), pct((x["net"] > 0).mean(), 1)])
    w("\n### Where the edge sits: fixed 1-contract trades sorted by volatility (Moreira–Muir Figure 1 style)\n")
    w(rows_table(diag, ["sorted by", "quintile", "trades", "mean P&L", "sd P&L", "mean / var (x1e4)",
                        "mean R", "win"]))
    # Harvey et al. §6: momentum-ness of 1/sigma
    r = sz.ret
    inv = 1.0 / sz.daily_vol_dollar(20)
    past = r.rolling(21).sum()
    corr = pd.concat([inv, past], axis=1).dropna().corr().iloc[0, 1]
    rm = r.dropna()
    mret = rm.groupby(rm.index.to_period("M")).sum()                  # monthly return
    mvar = (rm ** 2).groupby(rm.index.to_period("M")).sum()           # monthly variance from daily data
    lev = float(np.corrcoef(mret.iloc[1:], mvar.diff().iloc[1:])[0, 1])  # Harvey et al. Fig. 13 (right)

    # the video's halves test, like for like (its windows, its delta-free base, constant $ risk)
    sup = []
    vid = {"H1": VIDEO["H1 delta off"], "H2": VIDEO["H2 delta off"]}
    vid_r = {"H1": VIDEO["H1 fixed $ risk"], "H2": VIDEO["H2 fixed $ risk"]}
    for base_name, p in [("delta off", Params(delta="off")), ("as coded", Params())]:
        t_all = runs["delta off (video's base)" if base_name == "delta off" else "as coded"][0]
        for lab, a, b in [("H1 2021-01-01 → 2023-05-24", "2021-01-01", H_SPLIT),
                          ("H2 2023-05-25 → 2026-05-22", H_SPLIT, VIDEO_END),
                          ("full 2021-01-01 → 2026-05-22", "2021-01-01", VIDEO_END)]:
            sub = window(t_all, a, b)
            row = [base_name, lab, len(sub)]
            for nm, q in [("fixed", np.ones(len(sub))), ("risk", 1.0 / sub["risk_pts"].to_numpy())]:
                q = q / q.mean()
                ptq = M.pnl_table(sub, M.PURE, contracts=q)
                dd, _ = M.strategy_drawdown(bars, ptq, 100_000.0)
                row += [money(ptq["net"].sum()), money(dd), num(ptq["net"].sum() / dd)]
            key = lab[:2]
            if base_name == "delta off" and key in vid:
                row += [f"{vid[key]['ratio']:.1f} → {vid_r[key]['ratio']:.1f}"]
            elif base_name == "delta off":
                row += ["6.4 → 8.7"]
            else:
                row += ["–"]
            sup.append(row)
    w("\n### The video's halves test, like for like (no costs, mean 1 contract)\n")
    w(rows_table(sup, ["base", "window", "trades", "fixed net", "fixed DD", "fixed net/DD", "risk net", "risk DD",
                       "risk net/DD", "video fixed → risk net/DD"]))

    # integer implementations
    ir = []
    tr0 = tr
    for lab, q in [("fixed 1 NQ", np.ones(len(tr0))),
                   ("risk, MNQ steps (round to 0.1 NQ, min 0.1)", np.maximum(np.round(10 * W["risk"]) / 10, 0.1)),
                   ("ewma20, MNQ steps", np.maximum(np.round(10 * W["ewma20"]) / 10, 0.1))] + [
            (f"risk, whole NQ: floor(${B:,} / stop $), skip if 0", np.floor(B / (tr0["risk_pts"].to_numpy() * POINT_VALUE)))
            for B in (2_500, 3_000, 4_000, 5_000, 10_000)]:
        ptq = M.pnl_table(tr0, M.MC_NATIVE, contracts=q)
        row = [lab]
        for wn in ("H1", "H2", "H1+H2", "holdout"):
            a, b = WIN[wn]
            sub = window(ptq, a, b)
            dd, _ = M.strategy_drawdown(bars, sub, 100_000.0)
            row += [money(sub["net"].sum()), num(sub["net"].sum() / dd if dd else np.nan)]
        row += [num(np.mean(q[q > 0]), 2), int((q == 0).sum())]
        ir.append(row)
    w("\n### Tradable versions (MultiCharts-native costs per NQ-equivalent)\n")
    w(rows_table(ir, ["sizing", "net H1", "net/DD H1", "net H2", "net/DD H2", "net H1+H2", "net/DD H1+H2",
                      "net holdout", "net/DD holdout", "mean contracts", "skipped trades"]))

    # ------------------------------------------------------------------ figures
    pts_ = {k: M.pnl_table(tr, M.PURE, contracts=W[k]) for k in ["fixed", "risk", "ewma20"]}
    t_ex = {k: v.sort_values("i_out") for k, v in pts_.items()}
    ttt = t_ex["fixed"]["t_out"].dt.tz_localize(None).to_numpy()
    P.lines(ttt, {("fixed 1 NQ" if k == "fixed" else k + " (mean 1 NQ)"): np.cumsum(v["net"].to_numpy())
                  for k, v in t_ex.items()}, FIG / "vol_equity.png",
            "Same trades, three sizing rules (delta-free base, no costs)", "Cumulative P&L")
    dd_series = {}
    for k, v in t_ex.items():
        e = np.cumsum(v["net"].to_numpy())
        dd_series[("fixed 1 NQ" if k == "fixed" else k)] = e - np.maximum.accumulate(e)
    P.lines(ttt, dd_series, FIG / "vol_drawdown.png", "Closed-trade drawdown by sizing rule", "Drawdown")
    roll = {}
    for k in ["fixed", "risk", "ewma20"]:
        dly = ev[k]["all"]["daily"]
        r10 = V.to_10pct(dly)
        s21 = r10.rolling(21).sum()
        roll[("fixed 1 NQ" if k == "fixed" else k)] = (s21.rolling(252).std() * np.sqrt(252 / 21) * 100).to_numpy()
    P.lines(dly.index.to_numpy(), roll, FIG / "vol_rolling_vol.png",
            "Rolling 1-year volatility of 21-session P&L, each series scaled to 10 % (Harvey et al. Fig. 3)",
            "Annualised vol (%)", money=False)
    wt = pd.DataFrame({"day": tr["day"], "risk": W["risk"], "ewma20": W["ewma20"]}).set_index("day")
    P.lines(wt.index.to_numpy(), {"risk": wt["risk"].to_numpy(), "ewma20": wt["ewma20"].to_numpy()},
            FIG / "vol_weights.png", "Contracts per trade (mean 1 over H1+H2)", "NQ contracts", money=False)

    text = open(OUT / "_03_template.md").read()
    (OUT / "03_vol_sizing.md").write_text(text.format(protocol=PROTOCOL, tables="\n".join(L), corr=corr, lev=lev,
                                                        video_full=VIDEO["full, delta off, fixed $ risk"]))
    print("\n".join(L))
    print(f"\ncorr(1/sigma, past 21d return) = {corr:.3f}; corr(ret, d var) = {lev:.3f}")


if __name__ == "__main__":
    main()
