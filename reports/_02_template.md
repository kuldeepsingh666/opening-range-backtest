# 02 · The PDF's validation battery, re-run on the re-made trades

Same tests, same settings as PDF §04-§09, on the same window: the model as coded, 2021-01-01 → 2026-04-16. 1 NQ,
$100k initial capital.
- §05 shuffles the cost-free trades, as MultiCharts' own shuffled-trades analysis does.
- §06-§07 use the PDF's cost-loaded series: the script's $5.20 fee per trade.
- §08 uses MultiCharts-native costs: $4.50 per contract per side, plus $5 per market or stop fill.

## The short version

Every test in the PDFs gives the same answer on the re-made trades.

| § | test | PDF | this port |
|---|---|---|---|
| 04 | winners, with 95 % CI | 58.3 % [55.0 %, 61.7 %] | {winp:.1f} % [{ci_lo:.1f} %, {ci_hi:.1f} %] |
| 05 | realised drawdown vs 1,000 shuffles | "not a tail event" | {sh_rank:.0f}th percentile |
| 06 | EV per trade, $5.20 fee | $194 [$66, $324] | ${ev_fee:.0f} [${ev_fee_lo:.0f}, ${ev_fee_hi:.0f}] |
| 07 | median / 95th max drawdown, 821-trade paths | $28.8k / $50.5k | ${mc50:,.0f} / ${mc95:,.0f} |
| 08 | cost drag per trade | $17.86 | ${drag_trade:.2f} |
| 08 | largest winner / loser after costs | $9,811 / −$8,544 | ${bw_n:,.0f} / −${bl_neg:,.0f} |
| 09 | EV lower bound at +2 ticks of slippage | "confirm positive" | positive |

- **The edge is real, small, and diffuse.** EV 95 % CI excludes zero; no trade exceeds {share_max:.1f} % of gross
  profit (the PDF's "no single trade exceeds 6 %").
- **With the months after the PDF included** (to 2026-09-09):
  - EV per trade after MultiCharts costs is ${ev_all:.0f} [${ev_all_lo:.0f}, ${ev_all_hi:.0f}],
    P(EV ≤ 0) = {ev_all_p:.3f}, over {n_all} trades. Still positive, but weaker.
  - The worst closed-trade drawdown, ${dd_all:,.0f}, came after the PDF. It sits at the {pct_rank:.0f}th percentile
    of the Monte Carlo drawdowns the PDF-period trades imply: bad, but not yet a break.
  - The account is ${cur_dd:,.0f} below its peak at the end of the data.

## §04 Trade distribution

- {n} trades: {nw} winners, {nl} losers, {winp:.2f} % profitable.
- 95 % binomial CI [{ci_lo:.1f} %, {ci_hi:.1f} %], normal approximation. That is the PDF's method: its [55.0 %,
  61.7 %] follows from 480/823.
- The largest winner is {share_max:.2f} % of gross profit.
- On monthly P&L, the t-statistic is {t_month:.2f} and the Sharpe ratio (√12) {sharpe_m:.2f}.
  - PDF: "of order 2.4" and "near 1.4". Its own monthly mean and SD give t = 3.27.

## §05 Shuffled trade analysis, 1,000 permutations

{sh_tbl}

![shuffles](figs/val_shuffle.png)

- **Terminal P&L is the same in every order; the drawdown is not.**
- **The realised order is on the lucky side of typical.** Its drawdown sits at the {sh_rank:.0f}th percentile of the shuffles.
- **Budget for the shuffled 95th percentile**, as the PDF says: ${sh95:,.0f} here, "~$55k" there.

## §06 Expected value and bootstrap edge, 20,000 resamples

R = $1,500 per trade, as in the PDF.

{ev_tbl}

The PDF's EV ($194.26 on 820 trades) is closest to this port's *cost-free* EV. The PDF says its series was
cost-loaded, but its own totals ($165,715 over 823 trades = $201.35) would then imply the three trades it dropped
carried about $6.4k.

![EV bootstrap](figs/val_ev_boot.png)

## §07 Monte Carlo, 20,000 paths

Each path draws trades with replacement from the $5.20-fee series.
- The middle column uses the PDF's 821 trades per path, so it is directly comparable.
- The right column uses this sample's own count.

{mc_tbl}

![MC drawdowns](figs/val_mc_dd.png)

![MC paths](figs/val_mc_paths.png)

## §08 Cost-adjusted re-run (MultiCharts-native costs)

{cost_tbl}

- **The cost drag is ${drag:,.0f}** (${drag_trade:.2f} per trade; PDF $14,702 over 823 trades = $17.86).
  - Commission: ${comm:,.0f}.
  - Slippage: ${slip:,.0f}.
- **The extremes move exactly as the PDF prints them:**
  - the largest winner, a {bw_why} limit exit, goes ${bw_g:,.0f} → ${bw_n:,.0f}: $9 commission + $5 entry slippage;
  - the largest loser, an {bl_why} market exit, goes ${bl_g:,.0f} → ${bl_n:,.0f}: $9 + $5 + $5.

  That pins down MultiCharts' slippage rule: market and stop fills are slipped, limit fills are not.

![costs](figs/val_costs.png)

## §09 The PDF's "next checks before capital"

### Walk-forward: non-overlapping 12-month windows (MultiCharts costs)

There is nothing to fit (the rules are fixed), so this is a stability check. The last window is partial and holds
the months after the PDF.

{wf_tbl}

![windows](figs/val_windows.png)

- **Every window is profitable**, but no single window's EV is significant on its own: each CI crosses zero.
- **Reading the last window:** it is strong because Sep 2025-Apr 2026 was strong. The months after the PDF are
  negative (report 01).

### Slippage stress: +1 and +2 ticks on every slipped fill

{ss_tbl}

The EV confidence interval stays above zero at +2 ticks ($15 per slipped fill).

### Regime breakdown

The PDF asks for P&L by VIX quintile and by "NY-morning realized-vol buckets".
- **VIX:** not in the local data, so not done here.
- **Morning volatility:** the realized volatility of the opening range itself (1-minute returns, 09:30-10:00 ET).
  It is known before the first possible entry.

{reg1_tbl}

{reg2_tbl}

- **Dollar EV does not fall with volatility**; bigger ranges mean bigger trades.
- **The edge per unit of risk (EV in R) is thinnest in the most volatile fifth of mornings** (and the widest
  ranges).
- **This is Moreira & Muir's premise:** when volatility is high, expected return does not keep pace with risk. It is
  the reason to test volatility-managed sizing (report 03).

Re-run: `python3 validate.py` (≈10 s).
