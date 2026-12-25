# 03 · Can volatility-managed sizing improve the IVB model?

Sources:
- The volatility-papers PDF: Moreira & Muir (2017), *Volatility-Managed Portfolios*; Harvey, Hoyle, Korgaonkar,
  Rattray, Sargaison & Van Hemert (2018), *The Impact of Volatility Targeting*; Conti's two-page introduction.
- The companion video it points to, which applies the idea to this exact strategy.

The idea, from Conti's introduction: "improve a retail strategy without touching a single entry or exit rule."
Every scheme below trades the same trades as the published model; only the number of contracts changes.

## The short version

- **The video's rule is the only scheme that helps, and it helps risk far more than return.** The rule: constant
  dollar risk per trade, contracts ∝ 1 ÷ (entry − stop).
  - Same trades and the same average size (1 NQ), delta-free base, the video's full span (2021-01-04 →
    2026-05-22):

    | | fixed | constant $ risk |
    |---|---|---|
    | max drawdown | $26.5k | $18.3k (−31 %) |
    | vol of vol | 1.6 % | 0.8 % |
    | 1 % left tail | −5.6 % | −4.9 % |
    | Sharpe | 1.18 | 1.37 (p = 0.11, not significant) |
    | net profit | $164k | $145k (−12 %, same average bet) |
    | net ÷ max drawdown | 6.20 | 7.94 (+28 %) |
  - **The video's own halves test reproduces in direction, with a smaller gain:**

    | | this port, fixed → constant $ risk | the video |
    |---|---|---|
    | first half (2021-01-01 → 2023-05-24) | 2.16 → 2.68 | 2.0 → 3.3 |
    | second half | 4.16 → 5.36 | 4.3 → 6.0 |
    | full span | 6.20 → 7.94 | 6.4 → 8.7 |

    The video quotes "+20 %" because it measures against the delta-filtered 7.2. Its dollar profit nearly doubles
    ($170k → $317k) only because its average position did.
- **Against the pre-registered tests it improves drawdowns and tails, not risk-adjusted return.**
  - **Tails pass everywhere:** Harvey et al.'s left-tail test (T3) passes on every window and base, with and
    without costs.
  - **The video's halves test (T1) passes on its own split** (with and without costs).
  - On the pre-registered start (2021-12-01), T1 passes for the model as coded and narrowly fails for the
    delta-free base (first half 1.06 → 1.03).
  - **Sharpe (T2) and Moreira–Muir's alpha (T4) fail everywhere.** The best case is ΔSharpe +0.19, p = 0.11, and
    α t = 1.96: close to the pre-set bars (p < 0.10, t > 2), not over them.
- **The papers' own estimators do not reliably improve this strategy.** Harvey et al.'s EWMA of daily volatility
  (half-lives 10-90 days) and 5-minute realized volatility (5-60 days), and every Moreira–Muir variant (1/RV²,
  1/RV, capped, rolling, AR(1) expected variance), give:
  - ΔSharpe between −0.04 and +0.16 on the video's span (every p ≥ 0.18), and −0.15 to +0.09 on the
    pre-registered one;
  - for 1/RV², Moreira–Muir's headline scheme, the largest drawdown of all ($31.7k and $36.1k).
- **This is what Harvey et al. predict.** Their Sharpe gain comes through the leverage effect of long risk
  exposure: inverse-volatility sizing then leans into momentum. Here that channel is weak.
  - This model is flat every night.
  - In 2020-26 NQ, monthly returns against the change in monthly variance correlate at {lev:.2f}.
  - 1/σ barely tracks the past month's return (correlation {corr:.2f}).

  What volatility sizing does everywhere, they note, is thin the tails. That is exactly what shows up here.
- **Why the video's rule works where the papers' don't.** The trade's own stop distance is a same-day,
  trade-specific volatility measure. Sorted by it, the edge per unit of variance falls from 1.16 to 0.26 (×10⁻⁴)
  from the tightest to the widest fifth of trades (table below). Last month's index volatility is a much noisier
  proxy for today's opening range.
- **After the video (the holdout, 43 trades), every sizing loses.**
  - Constant dollar risk halves the loss (−$7.3k vs −$14.6k) and cuts the drawdown by 61 % ($15.7k vs $40.3k).
  - It had already cut the position to about half a contract as the ranges widened. That is the papers' main
    claim, the tail, seen out of sample.
- **My read.**
  - Adopt constant-dollar-risk sizing as risk control, in MNQ steps with a cap (×1.5-2 the average) for very tight
    ranges. It makes the same edge much easier to hold.
  - Don't expect it to add edge. No sizing turns the post-video months positive, and the edge itself is small.

## The protocol

{protocol}

**Extension, after the gap was filled.** The protocol's first half had to start on 2021-12-01 because NQ5 began
on 2021-09-12. With 2020-10-01 → 2021-09-12 fetched (`fetch_gap.py`), the same tests are re-run on the video's
exact split, from 2021-01-04, with the estimators warmed up on October-December 2020. Both sets are shown;
the pre-registered one comes first.

## Results

{tables}

## Reading the results

- **Same average bet, different risk.** All weights have a mean of 1 contract over H1+H2.
  - Constant dollar risk takes *less* dollar risk on wide-range days, when the edge per unit of risk is thinnest.
    Its equity curve therefore finishes a little lower but falls far less.
  - Scaled to the fixed model's drawdown instead, it would have earned about 28 % more.
- **The papers' estimators move size the wrong way for this trade, some of the time.**
  - EWMA and realized-volatility sizing respond to *yesterday's and last month's* index volatility. On any given
    day, today's opening range can be tight in a high-volatility month or wide in a quiet one.
  - Short half-lives (ewma10/20) do improve net ÷ drawdown on the video's span; ewma20 passes T1 and T3 there.
    But their Sharpe gain is small (+0.09, p = 0.23), and ewma20 fails T1 on the pre-registered start.
  - Inverse variance (Moreira–Muir's baseline) is the most aggressive: up to 3.9× after the calmest months.
  - Its worst drawdown ($36.1k, 15-17 October 2025) came when a quiet September set a large October position just
    before a violent week. A one-month-lagged estimate cannot see a spike coming; today's opening range can.
- **Capping helps the video's rule a little.** Moreira–Muir's Table V leverage caps, applied to constant $ risk
  (`risk_cap1.5`, `risk_cap2`):
  - they keep nearly all of the Sharpe gain;
  - they remove its worst feature, 8.8 contracts on the tightest-range day;
  - `risk_cap1.5` is the one variant that clears T1 and T3 in every set and base. It also clears T2 once
    (delta-free base, video's span, p = 0.09).

  It is secondary and was not pre-registered, so read it as a hypothesis for live testing, not a result.

![equity](figs/vol_equity.png)

![drawdown](figs/vol_drawdown.png)

![rolling vol](figs/vol_rolling_vol.png)

![weights](figs/vol_weights.png)

## Tradable versions

With MultiCharts-native costs, per NQ-equivalent, on the video's span:
- **MNQ steps.** Constant dollar risk in steps of one MNQ (0.1 NQ) keeps the benefit: net ÷ DD 6.95 vs 5.48 fixed.
- **Whole NQ contracts.** A dollar budget divided by the stop, rounded down, trade skipped if 0.
  - Small budgets skip many trades; around $5,000 it averages 2 contracts, like the video's run.
  - PDF 1's literal "$500,000 × 2 %" is a $10,000 budget: an average of 4.5 NQ, net $584k. Four and a half times
    the risk, about the same ratio.

Re-run: `python3 vol_sizing.py` (≈75 s).
