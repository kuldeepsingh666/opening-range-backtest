"""The PDFs' validation battery (§04-§09) on the re-made trade list.

    python3 validate.py        ->  reports/02_validation.md, reports/figs/val_*.png
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ivb import metrics as M
from ivb import plots as P
from ivb import robustness as R
from ivb.data import load_bars
from ivb.report import PDF_BINOM, PDF_COST, PDF_EV, PDF_MC, PDF_SHUFFLE, money, num, pct, rows_table
from ivb.strategy import Params, run

OUT = Path(__file__).resolve().parent / "reports"
FIG = OUT / "figs"
START, PDF_END, DATA_END = "2021-01-01", "2026-04-16", "2026-09-10"
FEE = M.Costs(per_trade=5.20)     # PDF 1: "Fees / contract $5.20", the cost load of the Python bootstrap (§06-§07)
CAP = 100_000.0


def window(df, a, b):
    return df[(df["day"] >= pd.Timestamp(a)) & (df["day"] < pd.Timestamp(b))]


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    bars = load_bars(5)
    tr_all = run(bars, Params(), START, DATA_END).trades
    tr = window(tr_all, START, PDF_END).reset_index(drop=True)
    gross = M.pnl_table(tr, M.PURE)
    fee = M.pnl_table(tr, FEE)
    mcn = M.pnl_table(tr, M.MC_NATIVE)
    g = gross.sort_values("i_out")["net"].to_numpy()
    x_fee = fee.sort_values("i_out")["net"].to_numpy()

    # §04 trade distribution
    nw = int((g > 0).sum())
    lo, hi = R.binom_ci(nw, len(g))
    share_max = g.max() / g[g > 0].sum()

    # §05 shuffled trades (MultiCharts' own analysis runs on the base, cost-free report)
    sh = R.shuffle(g, 1000)
    P.shuffled_paths(sh, np.cumsum(g), FIG / "val_shuffle.png",
                     "1,000 shuffled orders of the same trades (IVB as coded, no costs)")
    sh_rows = [
        ["Permutations run", f"{PDF_SHUFFLE['n_perm']:,}", f"{sh['n_perm']:,}"],
        ["Realised (base) max close-to-close DD", money(PDF_SHUFFLE["base_dd"]), money(sh["base_dd"])],
        ["Smallest shuffled DD", money(PDF_SHUFFLE["min_dd"]), money(sh["min_dd"])],
        ["Largest shuffled DD", money(PDF_SHUFFLE["max_dd"]), money(sh["max_dd"])],
        ["Median shuffled DD", "–", money(sh["p50"])],
        ["95th percentile shuffled DD", "~$55,000 (text)", money(sh["p95"])],
        ["Share of orders with a smaller DD than the realised one", "'near the median'", pct(sh["base_pct_rank"], 1)],
        ["All permutations end positive", "yes", "yes" if sh["all_positive"] else "no"],
    ]

    # §06 expected value bootstrap
    evs = {"no costs": R.bootstrap_ev(g), "$5.20/trade fee (PDF's cost load)": R.bootstrap_ev(x_fee),
           "MultiCharts-native costs": R.bootstrap_ev(mcn.sort_values("i_out")["net"].to_numpy())}
    ev_rows = [["PDF (n = 820, cost-loaded)", PDF_EV["n"], money(PDF_EV["ev"], 2), f"{PDF_EV['ev_r']:.4f} R",
                f"[{money(PDF_EV['ci'][0], 2)}, {money(PDF_EV['ci'][1], 2)}]",
                f"[{PDF_EV['ci_r'][0]:.4f}, {PDF_EV['ci_r'][1]:.4f}]", f"{PDF_EV['p_le0']:.3f}"]]
    for lab, b in evs.items():
        ev_rows.append([f"this port, {lab}", b["n"], money(b["ev"], 2), f"{b['ev_r']:.4f} R",
                        f"[{money(b['ci'][0], 2)}, {money(b['ci'][1], 2)}]", f"[{b['ci_r'][0]:.4f}, {b['ci_r'][1]:.4f}]",
                        f"{b['p_le0']:.4f}"])
    P.histogram(evs["$5.20/trade fee (PDF's cost load)"]["means"], 0.0, "EV = 0", FIG / "val_ev_boot.png",
                "Bootstrap distribution of EV per trade (20,000 resamples, $5.20 fee)", "EV per trade")

    # §07 Monte Carlo (the PDF's 821 trades per path, and our own count)
    mc_pdfn = R.monte_carlo(x_fee, 20_000, n_trades=PDF_MC["n_trades"])
    mc_own = R.monte_carlo(x_fee, 20_000)
    P.histogram(mc_pdfn["dds"], sh["base_dd"], f"realised ${sh['base_dd']:,.0f}", FIG / "val_mc_dd.png",
                "Monte Carlo max drawdown, 20,000 paths of 821 trades", "Maximum drawdown")
    P.mc_paths(mc_pdfn, FIG / "val_mc_paths.png", "100 of 20,000 bootstrap equity paths, with the 5-95 % band")
    mc_rows = []
    for q in (50, 75, 90, 95, 99):
        mc_rows.append([f"max DD, {q}th", money(PDF_MC["dd_pct"][q]), money(mc_pdfn["dd_pct"][q]),
                        money(mc_own["dd_pct"][q])])
    for q in (50, 75, 90, 95, 99):
        mc_rows.append([f"terminal P&L, {q}th", money(PDF_MC["term_pct"][q]), money(mc_pdfn["term_pct"][q]),
                        money(mc_own["term_pct"][q])])
    mc_rows.append(["P(max DD ≥ $15,000)", f"{PDF_MC['p_dd_ge']:.3f}", f"{mc_pdfn['p_dd_ge']:.3f}",
                    f"{mc_own['p_dd_ge']:.3f}"])
    mc_rows.append(["trades per path", "821", "821", f"{mc_own['n_trades']}"])

    # §08 cost-adjusted re-run
    sc = M.summary(bars, mcn, START, PDF_END, capital=CAP)
    sg = M.summary(bars, gross, START, PDF_END, capital=CAP)
    keys = ["Net Profit", "Gross Profit", "Gross Loss", "Adjusted Net Profit", "Return on Initial Capital",
            "Return on Account", "Max Strategy Drawdown", "Max Strategy Drawdown (%)",
            "Return on Max Strategy Drawdown", "Profit Factor", "Annual Rate of Return", "Avg Monthly Return",
            "Slippage Paid", "Commission Paid", "Percent Profitable", "Total # of Trades", "Number Winning Trades",
            "Number Losing Trades", "Avg Trade", "Average Winning Trade", "Average Losing Trade",
            "Ratio Avg Win / Avg Loss", "Largest Winning Trade", "Largest Losing Trade"]
    cost_rows = [[k, M.fmt(k, PDF_COST.get(k)), M.fmt(k, sc[k])] for k in keys]
    drag = sg["Net Profit"] - sc["Net Profit"]
    big_w = mcn.loc[gross["net"].idxmax()]
    big_l = mcn.loc[gross["net"].idxmin()]
    ce = gross.sort_values("i_out")
    P.lines(ce["t_out"].dt.tz_localize(None).to_numpy(),
            {"no costs": np.cumsum(ce["net"].to_numpy()),
             "MultiCharts-native costs": np.cumsum(mcn.sort_values("i_out")["net"].to_numpy())},
            FIG / "val_costs.png", "Closed-trade equity before and after costs (1 NQ)", "Cumulative P&L")

    # §09 next checks
    wf = R.windows(mcn, START, DATA_END, 12)
    wf_rows = [[f"{r['from']} → {r['to']}" + ("" if r["full window"] else " (partial)"), r["trades"],
                money(r["net"]), num(r["PF"]), f"{r['win %']:.1f}%", money(r["EV $"]),
                f"[{money(r['EV 2.5 %'])}, {money(r['EV 97.5 %'])}]"] for _, r in wf.iterrows()]
    P.bars([f"{str(r['from'])[:7]}" for _, r in wf.iterrows()], wf["net"].to_numpy(), FIG / "val_windows.png",
           "Net P&L per 12-month window (MultiCharts-native costs, 1 NQ)", "Net P&L")
    ss = R.slippage_stress(tr, M.MC_NATIVE)
    ss_rows = [[int(r["extra ticks / fill"]), money(r["slippage $/fill"]), money(r["net"]), money(r["EV $"], 2),
                f"[{money(r['EV 2.5 %'], 2)}, {money(r['EV 97.5 %'], 2)}]", f"{r['P(EV<=0)']:.4f}", num(r["PF"])]
               for _, r in ss.iterrows()]
    mrv = R.morning_rv(bars)
    lab = pd.Series(mcn["day"].dt.strftime("%Y%m%d").astype(int).map(mrv).to_numpy(), index=mcn.index)
    reg1 = R.by_bucket(mcn, lab, 5, "opening-range realised vol quintile")
    orb_w = pd.Series((mcn["orb_high"] - mcn["orb_low"]).to_numpy(), index=mcn.index)
    reg2 = R.by_bucket(mcn, orb_w, 5, "opening-range width quintile")

    def reg_rows(df):
        return [[i, int(r["trades"]), money(r["net $"]), money(r["EV $"]), f"{r['win %']:.1f}%",
                 f"{r['EV (R, own stop)']:.3f}", num(r["avg stop (pts)"], 0)] for i, r in df.iterrows()]

    # the same battery on all NQ5 data, including the months after the PDF
    mcn_all = M.pnl_table(window(tr_all, START, DATA_END), M.MC_NATIVE)
    x_all = mcn_all.sort_values("i_out")["net"].to_numpy()
    ev_all = R.bootstrap_ev(x_all)
    mc_all = R.monte_carlo(x_all, 20_000)
    e_all = np.cumsum(x_all)
    cur_dd = float(np.maximum.accumulate(np.r_[0, e_all]).max() - np.r_[0, e_all][-1])
    s_all = M.summary(bars, mcn_all, START, DATA_END, capital=CAP)
    cc_all = float(R.max_dd_paths(e_all[None, :])[0])
    pct_rank = float((mc_own["dds"] < cc_all).mean())

    # monthly t-stat and Sharpe as the PDF quotes them
    mon = gross.groupby(gross["t_out"].dt.tz_localize(None).dt.to_period("M"))["net"].sum()
    mon = mon.reindex(pd.period_range(START, pd.Timestamp(PDF_END) - pd.Timedelta(days=1), freq="M"), fill_value=0)
    t_month = mon.mean() / mon.std(ddof=1) * np.sqrt(len(mon))

    text = open(OUT / "_02_template.md").read()
    body = text.format(
        n=len(g), nw=nw, nl=int((g < 0).sum()), winp=100 * nw / len(g), ci_lo=100 * lo, ci_hi=100 * hi,
        pdf_ci_lo=100 * PDF_BINOM[0], pdf_ci_hi=100 * PDF_BINOM[1], share_max=100 * share_max,
        sh_tbl=rows_table(sh_rows, ["", "PDF", "this port"]),
        ev_tbl=rows_table(ev_rows, ["series", "n", "EV $/trade", "EV R/trade", "95 % CI ($)", "95 % CI (R)",
                                    "P(EV ≤ 0)"]),
        mc_tbl=rows_table(mc_rows, ["", "PDF (821 trades/path)", "this port, 821 trades/path",
                                    "this port, own count"]),
        cost_tbl=rows_table(cost_rows, ["", "PDF §08", "this port"]),
        drag=drag, drag_trade=drag / len(g), comm=sc["Commission Paid"], slip=sc["Slippage Paid"],
        bw_g=gross["net"].max(), bw_n=big_w["net"], bw_why=big_w["reason"], bl_g=gross["net"].min(),
        bl_n=big_l["net"], bl_why=big_l["reason"],
        wf_tbl=rows_table(wf_rows, ["window", "trades", "net", "PF", "win", "EV/trade", "EV 95 % CI"]),
        ss_tbl=rows_table(ss_rows, ["extra ticks per slipped fill", "slippage $/fill", "net", "EV/trade",
                                    "EV 95 % CI", "P(EV ≤ 0)", "PF"]),
        reg1_tbl=rows_table(reg_rows(reg1), [reg1.index.name, "trades", "net", "EV/trade", "win", "EV in R",
                                             "avg stop (pts)"]),
        reg2_tbl=rows_table(reg_rows(reg2), [reg2.index.name, "trades", "net", "EV/trade", "win", "EV in R",
                                             "avg stop (pts)"]),
        ev_all=ev_all["ev"], ev_all_lo=ev_all["ci"][0], ev_all_hi=ev_all["ci"][1], ev_all_p=ev_all["p_le0"],
        n_all=len(x_all), dd_all=cc_all, cur_dd=cur_dd, pct_rank=100 * pct_rank,
        mc95_all=mc_all["dd_pct"][95], t_month=t_month, sharpe_m=sg["Sharpe (monthly x sqrt 12)"],
        net_all=s_all["Net Profit"], bl_neg=-big_l["net"],
        ev_fee=evs["$5.20/trade fee (PDF's cost load)"]["ev"], ev_fee_lo=evs["$5.20/trade fee (PDF's cost load)"]["ci"][0],
        ev_fee_hi=evs["$5.20/trade fee (PDF's cost load)"]["ci"][1], mc50=mc_pdfn["dd_pct"][50],
        mc95=mc_pdfn["dd_pct"][95], sh_rank=100 * sh["base_pct_rank"], sh95=sh["p95"],
    )
    (OUT / "02_validation.md").write_text(body)
    print(body)


if __name__ == "__main__":
    main()
