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
| 04 | winners, with 95 % CI | 58.3 % [55.0 %, 61.7 %] | 58.0 % [54.7 %, 61.3 %] |
| 05 | realised drawdown vs 1,000 shuffles | "not a tail event" | 16th percentile |
| 06 | EV per trade, $5.20 fee | $194 [$66, $324] | $190 [$65, $316] |
| 07 | median / 95th max drawdown, 821-trade paths | $28.8k / $50.5k | $29,505 / $51,725 |
| 08 | cost drag per trade | $17.86 | $17.80 |
| 08 | largest winner / loser after costs | $9,811 / −$8,544 | $9,811 / −$8,544 |
| 09 | EV lower bound at +2 ticks of slippage | "confirm positive" | positive |

- **The edge is real, small, and diffuse.** EV 95 % CI excludes zero; no trade exceeds 1.3 % of gross
  profit (the PDF's "no single trade exceeds 6 %").
- **With the months after the PDF included** (to 2026-09-09):
  - EV per trade after MultiCharts costs is $157 [$29, $287],
    P(EV ≤ 0) = 0.009, over 918 trades. Still positive, but weaker.
  - The worst closed-trade drawdown, $37,369, came after the PDF. It sits at the 76th percentile
    of the Monte Carlo drawdowns the PDF-period trades imply: bad, but not yet a break.
  - The account is $31,237 below its peak at the end of the data.

## §04 Trade distribution

- 852 trades: 494 winners, 358 losers, 57.98 % profitable.
- 95 % binomial CI [54.7 %, 61.3 %], normal approximation. That is the PDF's method: its [55.0 %,
  61.7 %] follows from 480/823.
- The largest winner is 1.33 % of gross profit.
- On monthly P&L, the t-statistic is 3.17 and the Sharpe ratio (√12) 1.37.
  - PDF: "of order 2.4" and "near 1.4". Its own monthly mean and SD give t = 3.27.

## §05 Shuffled trade analysis, 1,000 permutations

|  | PDF | this port |
|---|---|---|
| Permutations run | 1,000 | 1,000 |
| Realised (base) max close-to-close DD | $22,215 | $23,190 |
| Smallest shuffled DD | $16,055 | $15,230 |
| Largest shuffled DD | $61,680 | $63,745 |
| Median shuffled DD | – | $29,095 |
| 95th percentile shuffled DD | ~$55,000 (text) | $45,321 |
| Share of orders with a smaller DD than the realised one | 'near the median' | 15.9% |
| All permutations end positive | yes | yes |

![shuffles](figs/val_shuffle.png)

- **Terminal P&L is the same in every order; the drawdown is not.**
- **The realised order is on the lucky side of typical.** Its drawdown sits at the 16th percentile of the shuffles.
- **Budget for the shuffled 95th percentile**, as the PDF says: $45,321 here, "~$55k" there.

## §06 Expected value and bootstrap edge, 20,000 resamples

R = $1,500 per trade, as in the PDF.

| series | n | EV $/trade | EV R/trade | 95 % CI ($) | 95 % CI (R) | P(EV ≤ 0) |
|---|---|---|---|---|---|---|
| PDF (n = 820, cost-loaded) | 820 | $194.26 | 0.1295 R | [$65.62, $323.70] | [0.0437, 0.2158] | 0.001 |
| this port, no costs | 852 | $195.53 | 0.1304 R | [$70.41, $321.36] | [0.0469, 0.2142] | 0.0013 |
| this port, $5.20/trade fee (PDF's cost load) | 852 | $190.33 | 0.1269 R | [$65.21, $316.16] | [0.0435, 0.2108] | 0.0019 |
| this port, MultiCharts-native costs | 852 | $177.73 | 0.1185 R | [$52.51, $303.65] | [0.0350, 0.2024] | 0.0032 |

The PDF's EV ($194.26 on 820 trades) is closest to this port's *cost-free* EV. The PDF says its series was
cost-loaded, but its own totals ($165,715 over 823 trades = $201.35) would then imply the three trades it dropped
carried about $6.4k.

![EV bootstrap](figs/val_ev_boot.png)

## §07 Monte Carlo, 20,000 paths

Each path draws trades with replacement from the $5.20-fee series.
- The middle column uses the PDF's 821 trades per path, so it is directly comparable.
- The right column uses this sample's own count.

|  | PDF (821 trades/path) | this port, 821 trades/path | this port, own count |
|---|---|---|---|
| max DD, 50th | $28,838 | $29,505 | $29,740 |
| max DD, 75th | $35,857 | $36,664 | $36,936 |
| max DD, 90th | $44,372 | $45,330 | $45,616 |
| max DD, 95th | $50,521 | $51,725 | $51,964 |
| max DD, 99th | $64,458 | $65,786 | $67,685 |
| terminal P&L, 50th | $159,588 | $156,568 | $162,465 |
| terminal P&L, 75th | $194,849 | $192,793 | $198,700 |
| terminal P&L, 90th | $228,861 | $225,542 | $232,958 |
| terminal P&L, 95th | $248,083 | $245,028 | $253,560 |
| terminal P&L, 99th | $283,204 | $281,786 | $291,562 |
| P(max DD ≥ $15,000) | 0.994 | 0.996 | 0.996 |
| trades per path | 821 | 821 | 852 |

![MC drawdowns](figs/val_mc_dd.png)

![MC paths](figs/val_mc_paths.png)

## §08 Cost-adjusted re-run (MultiCharts-native costs)

|  | PDF §08 | this port |
|---|---|---|
| Net Profit | $151,013.00 | $151,422.00 |
| Gross Profit | $699,570.00 | $729,675.00 |
| Gross Loss | ($548,557.00) | ($578,253.00) |
| Adjusted Net Profit | $89,508.79 | $88,066.34 |
| Return on Initial Capital | 151.01% | 151.42% |
| Return on Account | 670.19% | 635.48% |
| Max Strategy Drawdown | ($25,897.00) | ($27,340.00) |
| Max Strategy Drawdown (%) | (18.25%) | (19.86%) |
| Return on Max Strategy Drawdown | 5.83 | 5.54 |
| Profit Factor | 1.28 | 1.26 |
| Annual Rate of Return | 28.60% | 28.64% |
| Avg Monthly Return | $2,359.58 | $2,365.97 |
| Slippage Paid | $7,295.00 | $7,500.00 |
| Commission Paid | $7,407.00 | $7,668.00 |
| Percent Profitable | 57.72% | 57.51% |
| Total # of Trades | 823 | 852 |
| Number Winning Trades | 475 | 490 |
| Number Losing Trades | 348 | 362 |
| Avg Trade | $183.49 | $177.73 |
| Average Winning Trade | $1,472.78 | $1,489.13 |
| Average Losing Trade | ($1,576.31) | ($1,597.38) |
| Ratio Avg Win / Avg Loss | 0.93 | 0.93 |
| Largest Winning Trade | $9,811.00 | $9,811.00 |
| Largest Losing Trade | ($8,544.00) | ($8,544.00) |

- **The cost drag is $15,168** ($17.80 per trade; PDF $14,702 over 823 trades = $17.86).
  - Commission: $7,668.
  - Slippage: $7,500.
- **The extremes move exactly as the PDF prints them:**
  - the largest winner, a TP limit exit, goes $9,825 → $9,811: $9 commission + $5 entry slippage;
  - the largest loser, an EOD market exit, goes $-8,525 → $-8,544: $9 + $5 + $5.

  That pins down MultiCharts' slippage rule: market and stop fills are slipped, limit fills are not.

![costs](figs/val_costs.png)

## §09 The PDF's "next checks before capital"

### Walk-forward: non-overlapping 12-month windows (MultiCharts costs)

There is nothing to fit (the rules are fixed), so this is a stability check. The last window is partial and holds
the months after the PDF.

| window | trades | net | PF | win | EV/trade | EV 95 % CI |
|---|---|---|---|---|---|---|
| 2021-01-01 → 2021-12-31 | 158 | $26,833 | 1.35 | 60.1% | $170 | [-$56, $389] |
| 2022-01-01 → 2022-12-31 | 153 | $14,558 | 1.11 | 52.3% | $95 | [-$255, $440] |
| 2023-01-01 → 2023-12-31 | 162 | $28,567 | 1.30 | 59.9% | $176 | [-$64, $408] |
| 2024-01-01 → 2024-12-31 | 171 | $18,701 | 1.16 | 52.0% | $109 | [-$162, $370] |
| 2025-01-01 → 2025-12-31 | 166 | $42,066 | 1.33 | 62.0% | $253 | [-$104, $605] |
| 2026-01-01 → 2026-09-09 (partial) | 42 | $20,697 | 1.67 | 61.9% | $493 | [-$188, $1,206] |

![windows](figs/val_windows.png)

- **Every window is profitable**, but no single window's EV is significant on its own: each CI crosses zero.
- **Reading the last window:** it is strong because Sep 2025-Apr 2026 was strong. The months after the PDF are
  negative (report 01).

### Slippage stress: +1 and +2 ticks on every slipped fill

| extra ticks per slipped fill | slippage $/fill | net | EV/trade | EV 95 % CI | P(EV ≤ 0) | PF |
|---|---|---|---|---|---|---|
| 0 | $5 | $151,422 | $177.73 | [$49.19, $305.53] | 0.0037 | 1.26 |
| 1 | $10 | $143,922 | $168.92 | [$40.32, $296.83] | 0.0053 | 1.25 |
| 2 | $15 | $136,422 | $160.12 | [$31.45, $288.15] | 0.0077 | 1.23 |

The EV confidence interval stays above zero at +2 ticks ($15 per slipped fill).

### Regime breakdown

The PDF asks for P&L by VIX quintile and by "NY-morning realized-vol buckets".
- **VIX:** not in the local data, so not done here.
- **Morning volatility:** the realized volatility of the opening range itself (1-minute returns, 09:30-10:00 ET).
  It is known before the first possible entry.

| opening-range realised vol quintile | trades | net | EV/trade | win | EV in R | avg stop (pts) |
|---|---|---|---|---|---|---|
| Q1 | 171 | $27,836 | $163 | 58.5% | 0.119 | 74 |
| Q2 | 170 | $39,395 | $232 | 64.1% | 0.118 | 95 |
| Q3 | 170 | $26,765 | $157 | 57.1% | 0.081 | 112 |
| Q4 | 170 | $26,765 | $157 | 55.9% | 0.085 | 138 |
| Q5 | 171 | $30,661 | $179 | 52.0% | 0.033 | 196 |

| opening-range width quintile | trades | net | EV/trade | win | EV in R | avg stop (pts) |
|---|---|---|---|---|---|---|
| Q1 | 174 | $15,659 | $90 | 56.9% | 0.083 | 63 |
| Q2 | 167 | $24,852 | $149 | 58.1% | 0.106 | 88 |
| Q3 | 173 | $43,933 | $254 | 59.0% | 0.123 | 108 |
| Q4 | 167 | $31,912 | $191 | 58.7% | 0.072 | 140 |
| Q5 | 171 | $35,066 | $205 | 55.0% | 0.051 | 218 |

- **Dollar EV does not fall with volatility**; bigger ranges mean bigger trades.
- **The edge per unit of risk (EV in R) is thinnest in the most volatile fifth of mornings** (and the widest
  ranges).
- **This is Moreira & Muir's premise:** when volatility is high, expected return does not keep pace with risk. It is
  the reason to test volatility-managed sizing (report 03).

Re-run: `python3 validate.py` (≈10 s).
