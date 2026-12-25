# Findings in full

The sources and the data are described in [report 01](01_reproduction.md). "The PDF" and "the video" are the published
validation report and its companion video. The trades are simulated, and nothing here is advice.

## The verdict

**1. The strategy is reproduced.** PDF 2's code, run with MultiCharts' order semantics over the PDFs' own window
(2021-01-01 → 2026-04-16):

| 1 NQ, no costs | PDF (MultiCharts) | this port |
|---|---|---|
| net profit | $165,715 | **$166,590** |
| trades | 823 | 852 |
| winners | 58.3 % | 58.0 % |
| profit factor | 1.31 | 1.29 |
| average win / loss | $1,474 / −$1,580 | $1,494 / −$1,596 |
| annual rate of return | 31.38 % | 31.51 % |
| max strategy drawdown | $25,295 | $26,700 |

- **Exact matches:**
  - largest winner $9,825 and largest loser −$8,525; after costs $9,811 and −$8,544;
  - 12 consecutive winners.
- **Against the video's own runs:**
  - delta-free first half: $54,030 / $24,960 drawdown, against "$54-55k" / $25,000;
  - second half: $110,435 / $26,520, against $115,000 / $26,500.
- **What remains is the delta filter.** MultiCharts' `Upticks − Downticks` can only be approximated from bar data.
  It accounts for the 3.5 % extra trades and the $1.4k deeper drawdown; the published figures sit inside the spread
  of the proxies.
- **Two corrections to the PDFs:**
  - The numbers come from PDF 2's code (enter on a 5-minute close above the range, 1 contract, delta ≥ 200), not
    PDF 1's description (a buy stop at the range high, 2 %-of-$500k sizing).
  - The inputs are in Chicago time: the range is 09:30-10:00 New York, not "08:30 NY".
- **Details:** [reports/01_reproduction.md](01_reproduction.md).

**2. The PDF's statistical validation holds, number for number** ([reports/02_validation.md](02_validation.md)).

| test | PDF | this port |
|---|---|---|
| EV per trade | $194.26 [$65.62, $323.70] | $195.53 [$70.41, $321.36] |
| Monte Carlo max drawdown (821 trades): median / 95th / 99th | $28.8k / $50.5k / $64.5k | $29.5k / $51.7k / $65.8k |
| cost drag per trade | $17.86 | $17.80 |

- **The PDF's own "next checks" pass:** EV stays positive at +2 ticks of slippage, and every 12-month window is
  profitable.
- **The edge is small.** No 12-month window's EV is significant on its own.

**3. Volatility sizing: the video's constant-dollar-risk rule helps risk, not return**
([reports/03_vol_sizing.md](03_vol_sizing.md), pre-registered protocol).

- **The rule:** contracts ∝ 1 ÷ (entry − stop). At the same average size, over the video's span:

  | | fixed | constant $ risk |
  |---|---|---|
  | max drawdown | $26.5k | $18.3k (−31 %) |
  | net ÷ drawdown | 6.20 | 7.94 |
  | Sharpe | 1.18 | 1.37 (p = 0.11) |
- **On the video's own halves:**

  | | this port | the video |
  |---|---|---|
  | first half | 2.16 → 2.68 | 2.0 → 3.3 |
  | second half | 4.16 → 5.36 | 4.3 → 6.0 |

  Same direction, smaller gain.
- **Test results:** it passes the drawdown and tail tests and narrowly misses the Sharpe and alpha tests.
- **The papers' own market-volatility estimators do not reliably help this strategy** (Harvey EWMA and 5-minute
  realized vol, Moreira–Muir 1/RV², 1/RV, caps, expected variance): ΔSharpe −0.04 to +0.16, none significant.
- **Why:** the trade's stop distance is a better, same-day volatility measure than last month's index
  volatility.

**4. The model has lost money since it was published.**
- After the video (2026-05-26 → 2026-09-09): 43 trades, −$20.5k, PF 0.67, the deepest drawdown of the sample
  ($41k).
- That drawdown is at about the 76th percentile of what the PDF-period trades imply: bad, not yet a break.
- Constant-dollar-risk sizing halved the loss and cut the drawdown by 61 % because it had already shrunk the
  position.

**My read:**
- The base backtest is real but modest: about $31k a year per NQ, PF ≈ 1.3, a ~$27k drawdown.
- Volatility sizing is worth adopting as risk control, in MNQ steps with a size cap. Don't count on it for extra
  edge.
- Watch the live drawdown against the Monte Carlo 95th percentile (≈ $52k per NQ) before adding size.

## Limits

- **The delta filter is a proxy.**
  - Exact MultiCharts deltas need its own feed.
  - Databento trade-side data would give a true aggressor delta, which is what the video describes, but that is
    not what `Upticks − Downticks` computes either.
- **No VIX data locally**, so the PDF's VIX-quintile check is replaced by the opening range's own volatility.
- **Five years, mostly a bull market, long only.** The video's author notes the edge was much smaller before 2019.
