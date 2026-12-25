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
  - In 2020-26 NQ, monthly returns against the change in monthly variance correlate at -0.17.
  - 1/σ barely tracks the past month's return (correlation 0.09).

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


**Extension, after the gap was filled.** The protocol's first half had to start on 2021-12-01 because NQ5 began
on 2021-09-12. With 2020-10-01 → 2021-09-12 fetched (`fetch_gap.py`), the same tests are re-run on the video's
exact split, from 2021-01-04, with the estimators warmed up on October-December 2020. Both sets are shown;
the pre-registered one comes first.

## Results


## Pre-registered (H1 from 2021-12-01)


### delta off (video's base): all schemes, H1+H2 (2021-12-01 → 2026-05-22), no costs, mean 1 contract

| scheme | net | max strat DD | net/DD | net/DD H1 | net/DD H2 | Sharpe | ΔSharpe (p) | vol of vol | left 5% | left 1% | right 99% | MM α t | appraisal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | $136,905 | $26,520 | 5.16 | 1.06 | 4.16 | 1.11 | – | 1.5% | -4.3% | -5.5% | 8.2% | – | – |
| risk | $122,088 | $19,203 | 6.36 | 1.03 | 5.36 | 1.28 | +0.17 (0.15) | 0.6% | -4.0% | -4.9% | 7.5% | 1.65 | 0.65 |
| ewma20 | $125,553 | $24,809 | 5.06 | 0.94 | 4.54 | 1.09 | -0.02 (0.58) | 1.0% | -4.4% | -5.7% | 6.5% | 0.16 | 0.07 |
| mm_var | $152,924 | $36,093 | 4.24 | 0.89 | 3.87 | 1.21 | +0.09 (0.36) | 2.3% | -3.3% | -5.1% | 10.7% | 1.26 | 0.53 |
| ewma10 | $123,549 | $22,357 | 5.53 | 1.14 | 4.41 | 1.11 | -0.01 (0.53) | 0.9% | -4.3% | -5.4% | 6.9% | 0.36 | 0.15 |
| ewma40 | $125,569 | $28,478 | 4.41 | 0.83 | 4.19 | 1.06 | -0.05 (0.69) | 1.1% | -4.5% | -6.3% | 6.6% | -0.21 | -0.10 |
| ewma60 | $125,286 | $30,377 | 4.12 | 0.82 | 3.89 | 1.04 | -0.07 (0.77) | 1.1% | -4.6% | -6.6% | 6.9% | -0.47 | -0.22 |
| ewma90 | $125,546 | $31,252 | 4.02 | 0.88 | 3.68 | 1.03 | -0.08 (0.83) | 1.3% | -4.6% | -6.6% | 7.3% | -0.69 | -0.32 |
| rv5m5 | $114,512 | $25,889 | 4.42 | 1.02 | 4.04 | 1.04 | -0.07 (0.70) | 1.5% | -4.7% | -5.4% | 8.2% | 0.01 | 0.00 |
| rv5m15 | $117,743 | $26,264 | 4.48 | 0.93 | 4.36 | 1.04 | -0.07 (0.71) | 1.6% | -4.6% | -5.7% | 7.5% | -0.12 | -0.05 |
| rv5m25 | $118,854 | $26,208 | 4.53 | 0.94 | 4.22 | 1.03 | -0.08 (0.74) | 1.5% | -4.7% | -6.0% | 7.3% | -0.26 | -0.11 |
| rv5m40 | $119,424 | $28,513 | 4.19 | 0.89 | 3.97 | 1.02 | -0.09 (0.78) | 1.5% | -4.7% | -6.3% | 7.3% | -0.41 | -0.19 |
| rv5m60 | $119,852 | $30,273 | 3.96 | 0.89 | 3.72 | 1.01 | -0.10 (0.82) | 1.5% | -4.8% | -6.6% | 7.5% | -0.56 | -0.26 |
| mm_vol | $132,224 | $23,479 | 5.63 | 0.97 | 5.68 | 1.14 | +0.02 (0.44) | 0.8% | -4.1% | -5.1% | 6.3% | 0.58 | 0.26 |
| mm_var22 | $111,995 | $24,790 | 4.52 | 0.70 | 4.10 | 0.97 | -0.15 (0.72) | 1.7% | -4.6% | -7.4% | 8.4% | 0.18 | 0.08 |
| mm_exp | $129,827 | $26,440 | 4.91 | 0.55 | 5.62 | 1.08 | -0.03 (0.58) | 1.0% | -4.3% | -5.9% | 6.7% | 0.32 | 0.15 |
| mm_cap1 | $131,640 | $19,647 | 6.70 | 0.77 | 5.94 | 1.12 | +0.00 (0.51) | 0.7% | -3.9% | -4.6% | 6.1% | 0.47 | 0.22 |
| mm_cap1.5 | $133,998 | $25,127 | 5.33 | 0.88 | 4.75 | 1.12 | +0.01 (0.49) | 1.4% | -3.7% | -5.2% | 6.8% | 0.64 | 0.30 |
| strat20 | $125,444 | $24,741 | 5.07 | 0.80 | 4.54 | 1.06 | -0.05 (0.68) | 0.8% | -4.4% | -5.5% | 7.2% | -0.17 | -0.07 |
| strat60 | $124,679 | $27,857 | 4.48 | 0.72 | 3.99 | 1.04 | -0.07 (0.84) | 0.8% | -4.5% | -6.2% | 6.7% | -0.72 | -0.35 |
| risk_cap1.5 | $125,817 | $21,353 | 5.89 | 1.11 | 4.88 | 1.26 | +0.15 (0.17) | 0.7% | -4.1% | -5.0% | 7.7% | 1.51 | 0.59 |
| risk_cap2 | $124,218 | $20,243 | 6.14 | 1.04 | 5.16 | 1.27 | +0.16 (0.15) | 0.6% | -4.1% | -5.0% | 7.5% | 1.60 | 0.63 |

**Tests T1-T4, delta off (video's base)** (primary schemes vs fixed; capped variants are secondary)

| scheme | T1 net/DD both halves | T2 Sharpe | T3 left tail both halves | T4 MM alpha | same with MC costs (T1/T2/T3/T4) |
|---|---|---|---|---|---|
| risk | fail | fail | pass | fail | fail/fail/pass/fail |
| ewma20 | fail | fail | fail | fail | fail/fail/fail/fail |
| mm_var | fail | fail | pass | fail | fail/fail/pass/fail |
| risk_cap1.5 | pass | fail | pass | fail | pass/fail/pass/fail |
| risk_cap2 | fail | fail | pass | fail | fail/fail/pass/fail |

**By window, delta off (video's base)** (weights keep the H1+H2 scaling)

| scheme | window | trades | net | max strat DD | net/DD | Sharpe | mean contracts |
|---|---|---|---|---|---|---|---|
| fixed | H1 | 233 | $26,470 | $24,960 | 1.06 | 0.74 | 1.00 |
| fixed | H2 | 499 | $110,435 | $26,520 | 4.16 | 1.29 | 1.00 |
| fixed | holdout | 43 | -$14,605 | $40,260 | -0.36 | -0.99 | 1.00 |
| risk | H1 | 233 | $19,081 | $18,476 | 1.03 | 0.75 | 0.96 |
| risk | H2 | 499 | $103,007 | $19,203 | 5.36 | 1.55 | 1.02 |
| risk | holdout | 43 | -$7,683 | $16,512 | -0.47 | -0.85 | 0.49 |
| ewma20 | H1 | 233 | $23,343 | $24,809 | 0.94 | 0.66 | 1.01 |
| ewma20 | H2 | 499 | $102,210 | $22,516 | 4.54 | 1.32 | 1.00 |
| ewma20 | holdout | 43 | -$5,897 | $20,470 | -0.29 | -0.75 | 0.52 |
| mm_var | H1 | 233 | $13,104 | $14,691 | 0.89 | 0.55 | 0.66 |
| mm_var | H2 | 499 | $139,821 | $36,093 | 3.87 | 1.43 | 1.16 |
| mm_var | holdout | 43 | -$13,992 | $32,214 | -0.43 | -1.46 | 0.50 |

**With MultiCharts-native costs ($4.50/side + $5 per non-limit fill, per contract), delta off (video's base), H1+H2**

| scheme | net | max strat DD | net/DD | Sharpe | ΔSharpe (p) |
|---|---|---|---|---|---|
| fixed | $123,912 | $27,150 | 4.56 | 1.00 | – |
| risk | $109,253 | $19,602 | 5.57 | 1.14 | +0.14 (0.19) |
| ewma20 | $112,583 | $25,145 | 4.48 | 0.97 | -0.03 (0.60) |
| mm_var | $139,958 | $36,213 | 3.86 | 1.10 | +0.10 (0.35) |
| risk_cap1.5 | $112,954 | $21,754 | 5.19 | 1.12 | +0.12 (0.20) |
| risk_cap2 | $111,369 | $20,639 | 5.40 | 1.14 | +0.14 (0.19) |

**Weight distribution, delta off (video's base)** (contracts per trade, mean 1)

| scheme | P1 | P10 | P50 | P75 | P90 | P99 | max |
|---|---|---|---|---|---|---|---|
| risk | 0.28 | 0.46 | 0.87 | 1.17 | 1.57 | 2.38 | 8.78 |
| ewma20 | 0.43 | 0.61 | 0.93 | 1.20 | 1.36 | 1.45 | 1.50 |
| mm_var | 0.08 | 0.35 | 0.81 | 1.20 | 1.83 | 3.76 | 3.88 |
| mm_vol | 0.27 | 0.63 | 0.94 | 1.19 | 1.50 | 1.76 | 1.81 |
| mm_cap1.5 | 0.09 | 0.39 | 0.93 | 1.36 | 1.71 | 1.71 | 1.71 |
| rv5m15 | 0.39 | 0.59 | 0.97 | 1.22 | 1.40 | 1.55 | 1.61 |

### as coded: all schemes, H1+H2 (2021-12-01 → 2026-05-22), no costs, mean 1 contract

| scheme | net | max strat DD | net/DD | net/DD H1 | net/DD H2 | Sharpe | ΔSharpe (p) | vol of vol | left 5% | left 1% | right 99% | MM α t | appraisal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | $154,775 | $26,700 | 5.80 | 1.18 | 4.68 | 1.27 | – | 1.6% | -4.3% | -5.5% | 8.2% | – | – |
| risk | $134,413 | $19,541 | 6.88 | 1.23 | 5.70 | 1.42 | +0.15 (0.19) | 0.6% | -4.1% | -5.0% | 7.5% | 1.57 | 0.63 |
| ewma20 | $140,999 | $24,825 | 5.68 | 1.05 | 5.07 | 1.23 | -0.03 (0.61) | 0.9% | -4.4% | -5.8% | 6.5% | 0.10 | 0.04 |
| mm_var | $162,542 | $36,092 | 4.50 | 0.94 | 4.12 | 1.29 | +0.02 (0.47) | 2.1% | -3.4% | -5.1% | 10.7% | 1.09 | 0.45 |
| ewma10 | $137,730 | $22,398 | 6.15 | 1.25 | 4.90 | 1.24 | -0.03 (0.59) | 0.8% | -4.4% | -5.4% | 6.9% | 0.25 | 0.11 |
| ewma40 | $142,004 | $28,492 | 4.98 | 0.93 | 4.70 | 1.21 | -0.06 (0.71) | 0.9% | -4.5% | -6.4% | 6.6% | -0.25 | -0.12 |
| ewma60 | $142,130 | $30,385 | 4.68 | 0.93 | 4.39 | 1.19 | -0.08 (0.78) | 1.0% | -4.6% | -6.6% | 6.9% | -0.51 | -0.24 |
| ewma90 | $142,690 | $31,252 | 4.57 | 0.99 | 4.16 | 1.18 | -0.09 (0.84) | 1.2% | -4.6% | -6.6% | 7.3% | -0.74 | -0.35 |
| rv5m5 | $127,429 | $25,895 | 4.92 | 1.15 | 4.45 | 1.17 | -0.10 (0.76) | 1.4% | -4.7% | -5.4% | 8.1% | -0.14 | -0.06 |
| rv5m15 | $132,398 | $26,278 | 5.04 | 1.05 | 4.86 | 1.18 | -0.09 (0.75) | 1.5% | -4.7% | -5.7% | 7.5% | -0.19 | -0.08 |
| rv5m25 | $134,190 | $26,221 | 5.12 | 1.06 | 4.73 | 1.17 | -0.10 (0.77) | 1.4% | -4.7% | -6.0% | 7.2% | -0.31 | -0.14 |
| rv5m40 | $135,252 | $28,523 | 4.74 | 1.01 | 4.46 | 1.16 | -0.11 (0.80) | 1.3% | -4.8% | -6.4% | 7.2% | -0.47 | -0.21 |
| rv5m60 | $136,039 | $30,278 | 4.49 | 1.01 | 4.19 | 1.15 | -0.12 (0.83) | 1.4% | -4.8% | -6.6% | 7.3% | -0.62 | -0.28 |
| mm_vol | $146,216 | $23,481 | 6.23 | 1.06 | 6.25 | 1.26 | -0.00 (0.52) | 0.7% | -4.1% | -5.2% | 6.3% | 0.43 | 0.19 |
| mm_var22 | $124,345 | $24,870 | 5.00 | 0.77 | 4.54 | 1.08 | -0.19 (0.77) | 1.6% | -4.7% | -7.5% | 8.4% | 0.13 | 0.06 |
| mm_exp | $142,665 | $26,441 | 5.40 | 0.59 | 6.19 | 1.19 | -0.08 (0.67) | 0.9% | -4.3% | -6.0% | 6.7% | 0.16 | 0.07 |
| mm_cap1 | $148,831 | $20,025 | 7.43 | 0.81 | 6.63 | 1.27 | +0.00 (0.51) | 0.6% | -3.9% | -4.6% | 6.3% | 0.55 | 0.25 |
| mm_cap1.5 | $148,028 | $25,604 | 5.78 | 0.93 | 5.17 | 1.25 | -0.02 (0.54) | 1.3% | -3.8% | -5.3% | 6.8% | 0.59 | 0.27 |
| strat20 | $140,537 | $24,744 | 5.68 | 0.89 | 5.07 | 1.20 | -0.07 (0.74) | 0.7% | -4.5% | -5.6% | 7.2% | -0.30 | -0.13 |
| strat60 | $141,038 | $27,954 | 5.05 | 0.80 | 4.50 | 1.18 | -0.09 (0.85) | 0.8% | -4.6% | -6.3% | 6.7% | -0.81 | -0.39 |
| risk_cap1.5 | $138,627 | $21,694 | 6.39 | 1.29 | 5.22 | 1.39 | +0.13 (0.21) | 0.7% | -4.2% | -5.2% | 7.7% | 1.44 | 0.58 |
| risk_cap2 | $137,007 | $20,562 | 6.66 | 1.24 | 5.51 | 1.41 | +0.14 (0.19) | 0.6% | -4.1% | -5.1% | 7.6% | 1.55 | 0.62 |

**Tests T1-T4, as coded** (primary schemes vs fixed; capped variants are secondary)

| scheme | T1 net/DD both halves | T2 Sharpe | T3 left tail both halves | T4 MM alpha | same with MC costs (T1/T2/T3/T4) |
|---|---|---|---|---|---|
| risk | pass | fail | pass | fail | fail/fail/pass/fail |
| ewma20 | fail | fail | fail | fail | fail/fail/fail/fail |
| mm_var | fail | fail | pass | fail | fail/fail/pass/fail |
| risk_cap1.5 | pass | fail | pass | fail | pass/fail/pass/fail |
| risk_cap2 | pass | fail | pass | fail | pass/fail/pass/fail |

**By window, as coded** (weights keep the H1+H2 scaling)

| scheme | window | trades | net | max strat DD | net/DD | Sharpe | mean contracts |
|---|---|---|---|---|---|---|---|
| fixed | H1 | 233 | $29,725 | $25,125 | 1.18 | 0.83 | 1.00 |
| fixed | H2 | 496 | $125,050 | $26,700 | 4.68 | 1.48 | 1.00 |
| fixed | holdout | 43 | -$20,515 | $40,995 | -0.50 | -1.53 | 1.00 |
| risk | H1 | 233 | $22,951 | $18,626 | 1.23 | 0.88 | 0.96 |
| risk | H2 | 496 | $111,463 | $19,541 | 5.70 | 1.69 | 1.02 |
| risk | holdout | 43 | -$9,700 | $18,098 | -0.54 | -1.30 | 0.49 |
| ewma20 | H1 | 233 | $25,989 | $24,825 | 1.05 | 0.73 | 1.01 |
| ewma20 | H2 | 496 | $115,010 | $22,698 | 5.07 | 1.50 | 1.00 |
| ewma20 | holdout | 43 | -$8,817 | $20,828 | -0.42 | -1.25 | 0.52 |
| mm_var | H1 | 233 | $13,819 | $14,691 | 0.94 | 0.58 | 0.66 |
| mm_var | H2 | 496 | $148,723 | $36,092 | 4.12 | 1.53 | 1.16 |
| mm_var | holdout | 43 | -$15,475 | $32,798 | -0.47 | -1.64 | 0.50 |

**With MultiCharts-native costs ($4.50/side + $5 per non-limit fill, per contract), as coded, H1+H2**

| scheme | net | max strat DD | net/DD | Sharpe | ΔSharpe (p) |
|---|---|---|---|---|---|
| fixed | $141,844 | $27,340 | 5.19 | 1.16 | – |
| risk | $121,628 | $19,943 | 6.10 | 1.28 | +0.12 (0.23) |
| ewma20 | $128,089 | $25,161 | 5.09 | 1.11 | -0.04 (0.64) |
| mm_var | $149,618 | $36,212 | 4.13 | 1.18 | +0.02 (0.46) |
| risk_cap1.5 | $125,819 | $22,097 | 5.69 | 1.26 | +0.10 (0.24) |
| risk_cap2 | $124,214 | $20,959 | 5.93 | 1.27 | +0.12 (0.23) |

**Weight distribution, as coded** (contracts per trade, mean 1)

| scheme | P1 | P10 | P50 | P75 | P90 | P99 | max |
|---|---|---|---|---|---|---|---|
| risk | 0.28 | 0.47 | 0.88 | 1.17 | 1.58 | 2.41 | 7.05 |
| ewma20 | 0.43 | 0.61 | 0.93 | 1.20 | 1.36 | 1.45 | 1.50 |
| mm_var | 0.08 | 0.35 | 0.81 | 1.20 | 1.83 | 3.76 | 3.88 |
| mm_vol | 0.27 | 0.63 | 0.94 | 1.19 | 1.50 | 1.76 | 1.81 |
| mm_cap1.5 | 0.09 | 0.39 | 0.92 | 1.36 | 1.71 | 1.71 | 1.71 |
| rv5m15 | 0.39 | 0.59 | 0.97 | 1.22 | 1.40 | 1.55 | 1.61 |

## Extended (H1 from 2021-01-04, the video's split)


### delta off (video's base): all schemes, H1+H2 (2021-01-04 → 2026-05-22), no costs, mean 1 contract

| scheme | net | max strat DD | net/DD | net/DD H1 | net/DD H2 | Sharpe | ΔSharpe (p) | vol of vol | left 5% | left 1% | right 99% | MM α t | appraisal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | $164,465 | $26,520 | 6.20 | 2.16 | 4.16 | 1.18 | – | 1.6% | -4.3% | -5.6% | 8.5% | – | – |
| risk | $145,479 | $18,311 | 7.94 | 2.68 | 5.36 | 1.37 | +0.19 (0.11) | 0.8% | -4.0% | -4.9% | 7.5% | 1.96 | 0.70 |
| ewma20 | $160,892 | $23,066 | 6.98 | 2.86 | 4.54 | 1.27 | +0.09 (0.23) | 1.4% | -4.2% | -5.6% | 6.5% | 1.21 | 0.48 |
| mm_var | $183,570 | $31,663 | 5.80 | 3.22 | 3.87 | 1.34 | +0.16 (0.26) | 2.1% | -3.2% | -4.7% | 10.1% | 1.76 | 0.67 |
| ewma10 | $159,624 | $20,637 | 7.73 | 3.35 | 4.41 | 1.29 | +0.12 (0.18) | 1.2% | -4.2% | -5.2% | 7.0% | 1.44 | 0.55 |
| ewma40 | $158,268 | $26,857 | 5.89 | 2.31 | 4.19 | 1.21 | +0.03 (0.39) | 1.5% | -4.4% | -6.2% | 6.5% | 0.63 | 0.26 |
| ewma60 | $156,452 | $28,931 | 5.41 | 2.11 | 3.89 | 1.17 | -0.01 (0.54) | 1.6% | -4.5% | -6.5% | 6.8% | 0.22 | 0.09 |
| ewma90 | $155,456 | $30,030 | 5.18 | 2.04 | 3.68 | 1.14 | -0.03 (0.67) | 1.8% | -4.6% | -6.6% | 7.3% | -0.15 | -0.06 |
| rv5m5 | $146,110 | $24,001 | 6.09 | 2.68 | 4.04 | 1.21 | +0.03 (0.40) | 1.6% | -4.5% | -5.3% | 7.8% | 0.80 | 0.30 |
| rv5m15 | $151,524 | $24,347 | 6.22 | 2.67 | 4.36 | 1.21 | +0.03 (0.40) | 1.8% | -4.5% | -5.6% | 7.2% | 0.78 | 0.30 |
| rv5m25 | $151,940 | $24,375 | 6.23 | 2.63 | 4.22 | 1.19 | +0.01 (0.46) | 1.8% | -4.5% | -5.8% | 7.0% | 0.58 | 0.23 |
| rv5m40 | $151,244 | $26,674 | 5.67 | 2.37 | 3.97 | 1.16 | -0.01 (0.55) | 1.8% | -4.6% | -6.2% | 7.0% | 0.31 | 0.13 |
| rv5m60 | $150,536 | $28,497 | 5.28 | 2.21 | 3.72 | 1.14 | -0.04 (0.64) | 1.9% | -4.7% | -6.4% | 7.3% | 0.06 | 0.02 |
| mm_vol | $161,784 | $21,604 | 7.49 | 2.82 | 5.68 | 1.26 | +0.08 (0.29) | 1.0% | -4.0% | -5.0% | 6.3% | 1.12 | 0.44 |
| mm_var22 | $160,369 | $21,460 | 7.47 | 4.39 | 4.10 | 1.26 | +0.08 (0.37) | 1.9% | -4.1% | -6.7% | 9.2% | 1.32 | 0.53 |
| mm_exp | $154,306 | $23,998 | 6.43 | 2.07 | 5.62 | 1.15 | -0.03 (0.57) | 1.2% | -4.1% | -5.6% | 6.3% | 0.54 | 0.21 |
| mm_cap1 | $160,893 | $20,112 | 8.00 | 2.73 | 5.60 | 1.22 | +0.04 (0.42) | 0.9% | -3.8% | -4.8% | 6.5% | 0.82 | 0.34 |
| mm_cap1.5 | $164,159 | $22,574 | 7.27 | 3.17 | 4.90 | 1.23 | +0.06 (0.40) | 1.5% | -3.7% | -5.3% | 7.0% | 1.03 | 0.43 |
| strat20 | $158,605 | $23,031 | 6.89 | 2.61 | 4.54 | 1.22 | +0.04 (0.33) | 1.1% | -4.3% | -5.4% | 7.0% | 0.85 | 0.32 |
| strat60 | $154,996 | $26,226 | 5.91 | 2.15 | 3.99 | 1.17 | -0.01 (0.56) | 1.2% | -4.5% | -6.2% | 6.6% | 0.14 | 0.06 |
| risk_cap1.5 | $153,511 | $20,302 | 7.56 | 2.89 | 4.91 | 1.37 | +0.20 (0.09) | 0.8% | -4.1% | -5.1% | 7.6% | 2.00 | 0.72 |
| risk_cap2 | $149,167 | $19,277 | 7.74 | 2.71 | 5.18 | 1.37 | +0.19 (0.10) | 0.8% | -4.0% | -5.0% | 7.5% | 1.95 | 0.70 |

**Tests T1-T4, delta off (video's base)** (primary schemes vs fixed; capped variants are secondary)

| scheme | T1 net/DD both halves | T2 Sharpe | T3 left tail both halves | T4 MM alpha | same with MC costs (T1/T2/T3/T4) |
|---|---|---|---|---|---|
| risk | pass | fail | pass | fail | pass/fail/pass/fail |
| ewma20 | pass | fail | pass | fail | pass/fail/pass/fail |
| mm_var | fail | fail | pass | fail | fail/fail/pass/fail |
| risk_cap1.5 | pass | pass | pass | fail | pass/fail/pass/fail |
| risk_cap2 | pass | fail | pass | fail | pass/fail/pass/fail |

**By window, delta off (video's base)** (weights keep the H1+H2 scaling)

| scheme | window | trades | net | max strat DD | net/DD | Sharpe | mean contracts |
|---|---|---|---|---|---|---|---|
| fixed | H1 | 379 | $54,030 | $24,960 | 2.16 | 1.02 | 1.00 |
| fixed | H2 | 499 | $110,435 | $26,520 | 4.16 | 1.29 | 1.00 |
| fixed | holdout | 43 | -$14,605 | $40,260 | -0.36 | -0.99 | 1.00 |
| risk | H1 | 379 | $47,254 | $17,619 | 2.68 | 1.13 | 1.04 |
| risk | H2 | 499 | $98,224 | $18,311 | 5.36 | 1.55 | 0.97 |
| risk | holdout | 43 | -$7,327 | $15,745 | -0.47 | -0.85 | 0.47 |
| ewma20 | H1 | 379 | $65,863 | $23,066 | 2.86 | 1.21 | 1.10 |
| ewma20 | H2 | 499 | $95,029 | $20,934 | 4.54 | 1.32 | 0.93 |
| ewma20 | holdout | 43 | -$5,483 | $19,032 | -0.29 | -0.75 | 0.48 |
| mm_var | H1 | 379 | $60,913 | $18,899 | 3.22 | 1.22 | 0.98 |
| mm_var | H2 | 499 | $122,657 | $31,663 | 3.87 | 1.43 | 1.02 |
| mm_var | holdout | 43 | -$12,274 | $28,260 | -0.43 | -1.46 | 0.44 |

**With MultiCharts-native costs ($4.50/side + $5 per non-limit fill, per contract), delta off (video's base), H1+H2**

| scheme | net | max strat DD | net/DD | Sharpe | ΔSharpe (p) |
|---|---|---|---|---|---|
| fixed | $148,833 | $27,150 | 5.48 | 1.06 | – |
| risk | $129,977 | $18,692 | 6.95 | 1.22 | +0.16 (0.15) |
| ewma20 | $145,268 | $23,378 | 6.21 | 1.14 | +0.08 (0.25) |
| mm_var | $167,939 | $31,768 | 5.29 | 1.22 | +0.16 (0.26) |
| risk_cap1.5 | $138,000 | $20,686 | 6.67 | 1.23 | +0.17 (0.12) |
| risk_cap2 | $133,660 | $19,657 | 6.80 | 1.22 | +0.16 (0.14) |

**Weight distribution, delta off (video's base)** (contracts per trade, mean 1)

| scheme | P1 | P10 | P50 | P75 | P90 | P99 | max |
|---|---|---|---|---|---|---|---|
| risk | 0.28 | 0.46 | 0.88 | 1.19 | 1.56 | 2.40 | 8.38 |
| ewma20 | 0.40 | 0.59 | 0.95 | 1.20 | 1.33 | 1.79 | 1.99 |
| mm_var | 0.07 | 0.34 | 0.79 | 1.31 | 1.82 | 3.29 | 3.40 |
| mm_vol | 0.25 | 0.60 | 0.92 | 1.17 | 1.45 | 1.95 | 2.03 |
| mm_cap1.5 | 0.08 | 0.39 | 0.91 | 1.51 | 1.73 | 1.73 | 1.73 |
| rv5m15 | 0.36 | 0.56 | 0.99 | 1.23 | 1.40 | 1.63 | 1.77 |

### as coded: all schemes, H1+H2 (2021-01-04 → 2026-05-22), no costs, mean 1 contract

| scheme | net | max strat DD | net/DD | net/DD H1 | net/DD H2 | Sharpe | ΔSharpe (p) | vol of vol | left 5% | left 1% | right 99% | MM α t | appraisal |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed | $180,870 | $26,700 | 6.77 | 2.22 | 4.68 | 1.30 | – | 1.7% | -4.3% | -5.7% | 8.5% | – | – |
| risk | $155,234 | $18,619 | 8.34 | 2.76 | 5.70 | 1.46 | +0.16 (0.16) | 0.8% | -4.0% | -5.0% | 7.6% | 1.80 | 0.66 |
| ewma20 | $173,045 | $23,072 | 7.50 | 2.87 | 5.07 | 1.37 | +0.07 (0.29) | 1.2% | -4.3% | -5.6% | 6.5% | 1.04 | 0.42 |
| mm_var | $189,014 | $31,649 | 5.97 | 3.13 | 4.12 | 1.38 | +0.08 (0.37) | 2.0% | -3.2% | -4.8% | 10.2% | 1.52 | 0.57 |
| ewma10 | $170,346 | $20,667 | 8.24 | 3.35 | 4.90 | 1.39 | +0.08 (0.25) | 1.0% | -4.2% | -5.3% | 6.9% | 1.23 | 0.48 |
| ewma40 | $171,684 | $26,862 | 6.39 | 2.34 | 4.70 | 1.31 | +0.01 (0.46) | 1.3% | -4.5% | -6.2% | 6.5% | 0.49 | 0.21 |
| ewma60 | $170,526 | $28,932 | 5.89 | 2.15 | 4.39 | 1.28 | -0.02 (0.60) | 1.5% | -4.6% | -6.6% | 6.8% | 0.10 | 0.04 |
| ewma90 | $170,086 | $30,026 | 5.66 | 2.09 | 4.16 | 1.26 | -0.05 (0.72) | 1.6% | -4.6% | -6.6% | 7.3% | -0.26 | -0.11 |
| rv5m5 | $155,660 | $24,000 | 6.49 | 2.71 | 4.45 | 1.29 | -0.01 (0.54) | 1.5% | -4.6% | -5.3% | 7.7% | 0.54 | 0.21 |
| rv5m15 | $162,843 | $24,351 | 6.69 | 2.69 | 4.86 | 1.31 | +0.00 (0.49) | 1.6% | -4.5% | -5.6% | 7.2% | 0.60 | 0.23 |
| rv5m25 | $164,002 | $24,378 | 6.73 | 2.67 | 4.73 | 1.29 | -0.01 (0.54) | 1.6% | -4.6% | -5.9% | 7.0% | 0.42 | 0.17 |
| rv5m40 | $163,933 | $26,676 | 6.15 | 2.41 | 4.46 | 1.27 | -0.03 (0.63) | 1.6% | -4.7% | -6.2% | 7.0% | 0.16 | 0.07 |
| rv5m60 | $163,750 | $28,494 | 5.75 | 2.26 | 4.19 | 1.25 | -0.06 (0.70) | 1.7% | -4.7% | -6.5% | 7.3% | -0.09 | -0.03 |
| mm_vol | $172,326 | $21,600 | 7.98 | 2.81 | 6.25 | 1.34 | +0.04 (0.39) | 0.8% | -4.0% | -5.1% | 6.3% | 0.89 | 0.35 |
| mm_var22 | $167,160 | $21,515 | 7.77 | 4.22 | 4.54 | 1.32 | +0.02 (0.47) | 1.8% | -4.1% | -6.7% | 9.2% | 1.16 | 0.47 |
| mm_exp | $162,606 | $23,992 | 6.78 | 1.97 | 6.19 | 1.21 | -0.09 (0.70) | 1.1% | -4.1% | -5.7% | 6.4% | 0.26 | 0.10 |
| mm_cap1 | $174,207 | $20,500 | 8.50 | 2.67 | 6.20 | 1.32 | +0.02 (0.45) | 0.8% | -3.8% | -4.8% | 6.3% | 0.78 | 0.32 |
| mm_cap1.5 | $173,853 | $22,985 | 7.56 | 3.10 | 5.32 | 1.31 | +0.01 (0.48) | 1.4% | -3.7% | -5.4% | 7.0% | 0.88 | 0.36 |
| strat20 | $170,285 | $23,024 | 7.40 | 2.61 | 5.07 | 1.32 | +0.01 (0.45) | 1.0% | -4.4% | -5.5% | 7.0% | 0.60 | 0.23 |
| strat60 | $168,255 | $26,312 | 6.39 | 2.15 | 4.50 | 1.27 | -0.03 (0.66) | 1.2% | -4.5% | -6.2% | 6.6% | -0.08 | -0.03 |
| risk_cap1.5 | $163,662 | $20,625 | 7.94 | 2.95 | 5.26 | 1.47 | +0.16 (0.13) | 0.8% | -4.1% | -5.2% | 7.7% | 1.84 | 0.68 |
| risk_cap2 | $159,480 | $19,575 | 8.15 | 2.80 | 5.54 | 1.46 | +0.16 (0.14) | 0.8% | -4.1% | -5.0% | 7.5% | 1.83 | 0.67 |

**Tests T1-T4, as coded** (primary schemes vs fixed; capped variants are secondary)

| scheme | T1 net/DD both halves | T2 Sharpe | T3 left tail both halves | T4 MM alpha | same with MC costs (T1/T2/T3/T4) |
|---|---|---|---|---|---|
| risk | pass | fail | pass | fail | pass/fail/pass/fail |
| ewma20 | pass | fail | pass | fail | pass/fail/pass/fail |
| mm_var | fail | fail | pass | fail | fail/fail/pass/fail |
| risk_cap1.5 | pass | fail | pass | fail | pass/fail/pass/fail |
| risk_cap2 | pass | fail | pass | fail | pass/fail/pass/fail |

**By window, as coded** (weights keep the H1+H2 scaling)

| scheme | window | trades | net | max strat DD | net/DD | Sharpe | mean contracts |
|---|---|---|---|---|---|---|---|
| fixed | H1 | 379 | $55,820 | $25,125 | 2.22 | 1.05 | 1.00 |
| fixed | H2 | 496 | $125,050 | $26,700 | 4.68 | 1.48 | 1.00 |
| fixed | holdout | 43 | -$20,515 | $40,995 | -0.50 | -1.53 | 1.00 |
| risk | H1 | 379 | $49,032 | $17,747 | 2.76 | 1.17 | 1.04 |
| risk | H2 | 496 | $106,202 | $18,619 | 5.70 | 1.69 | 0.97 |
| risk | holdout | 43 | -$9,242 | $17,243 | -0.54 | -1.30 | 0.47 |
| ewma20 | H1 | 379 | $66,157 | $23,072 | 2.87 | 1.21 | 1.10 |
| ewma20 | H2 | 496 | $106,888 | $21,095 | 5.07 | 1.50 | 0.93 |
| ewma20 | holdout | 43 | -$8,195 | $19,357 | -0.42 | -1.25 | 0.49 |
| mm_var | H1 | 379 | $58,602 | $18,711 | 3.13 | 1.18 | 0.98 |
| mm_var | H2 | 496 | $130,412 | $31,649 | 4.12 | 1.53 | 1.02 |
| mm_var | holdout | 43 | -$13,570 | $28,760 | -0.47 | -1.64 | 0.44 |

**With MultiCharts-native costs ($4.50/side + $5 per non-limit fill, per contract), as coded, H1+H2**

| scheme | net | max strat DD | net/DD | Sharpe | ΔSharpe (p) |
|---|---|---|---|---|---|
| fixed | $165,295 | $27,340 | 6.05 | 1.18 | – |
| risk | $139,776 | $19,001 | 7.36 | 1.31 | +0.13 (0.21) |
| ewma20 | $157,473 | $23,384 | 6.73 | 1.24 | +0.06 (0.31) |
| mm_var | $173,419 | $31,754 | 5.46 | 1.27 | +0.08 (0.37) |
| risk_cap1.5 | $148,200 | $21,010 | 7.05 | 1.32 | +0.14 (0.17) |
| risk_cap2 | $144,025 | $19,957 | 7.22 | 1.32 | +0.13 (0.19) |

**Weight distribution, as coded** (contracts per trade, mean 1)

| scheme | P1 | P10 | P50 | P75 | P90 | P99 | max |
|---|---|---|---|---|---|---|---|
| risk | 0.27 | 0.46 | 0.88 | 1.19 | 1.56 | 2.42 | 6.72 |
| ewma20 | 0.40 | 0.59 | 0.95 | 1.21 | 1.34 | 1.79 | 1.99 |
| mm_var | 0.07 | 0.34 | 0.79 | 1.31 | 1.83 | 3.29 | 3.40 |
| mm_vol | 0.25 | 0.60 | 0.92 | 1.17 | 1.45 | 1.95 | 2.03 |
| mm_cap1.5 | 0.08 | 0.39 | 0.91 | 1.51 | 1.73 | 1.73 | 1.73 |
| rv5m15 | 0.36 | 0.56 | 0.99 | 1.23 | 1.40 | 1.63 | 1.77 |

## Diagnostics and tradable versions (extended set, delta-free base)


### Where the edge sits: fixed 1-contract trades sorted by volatility (Moreira–Muir Figure 1 style)

| sorted by | quintile | trades | mean P&L | sd P&L | mean / var (x1e4) | mean R | win |
|---|---|---|---|---|---|---|---|
| prior-month realized vol (Moreira–Muir sort) | Q1 | 185 | $232 | $1,460 | 1.09 | 0.108 | 61.1% |
| prior-month realized vol (Moreira–Muir sort) | Q2 | 184 | $204 | $1,647 | 0.75 | 0.108 | 59.2% |
| prior-month realized vol (Moreira–Muir sort) | Q3 | 184 | $117 | $1,694 | 0.41 | 0.049 | 54.9% |
| prior-month realized vol (Moreira–Muir sort) | Q4 | 184 | $6 | $2,226 | 0.01 | 0.031 | 55.4% |
| prior-month realized vol (Moreira–Muir sort) | Q5 | 184 | $253 | $2,715 | 0.34 | 0.085 | 56.0% |
| EWMA-20 daily $ vol | Q1 | 185 | $185 | $1,406 | 0.94 | 0.098 | 61.6% |
| EWMA-20 daily $ vol | Q2 | 184 | $225 | $1,539 | 0.95 | 0.129 | 58.2% |
| EWMA-20 daily $ vol | Q3 | 184 | $44 | $1,808 | 0.13 | 0.017 | 54.3% |
| EWMA-20 daily $ vol | Q4 | 184 | $79 | $2,211 | 0.16 | 0.045 | 56.5% |
| EWMA-20 daily $ vol | Q5 | 184 | $279 | $2,746 | 0.37 | 0.092 | 56.0% |
| stop distance (entry − ORB low) | Q1 | 185 | $122 | $1,025 | 1.16 | 0.091 | 56.8% |
| stop distance (entry − ORB low) | Q2 | 184 | $222 | $1,441 | 1.07 | 0.128 | 61.4% |
| stop distance (entry − ORB low) | Q3 | 186 | $189 | $1,686 | 0.66 | 0.080 | 57.5% |
| stop distance (entry − ORB low) | Q4 | 182 | $23 | $2,108 | 0.05 | 0.011 | 53.3% |
| stop distance (entry − ORB low) | Q5 | 184 | $256 | $3,107 | 0.26 | 0.069 | 57.6% |

### The video's halves test, like for like (no costs, mean 1 contract)

| base | window | trades | fixed net | fixed DD | fixed net/DD | risk net | risk DD | risk net/DD | video fixed → risk net/DD |
|---|---|---|---|---|---|---|---|---|---|
| delta off | H1 2021-01-01 → 2023-05-24 | 379 | $54,030 | $24,960 | 2.16 | $45,479 | $16,957 | 2.68 | 2.0 → 3.3 |
| delta off | H2 2023-05-25 → 2026-05-22 | 499 | $110,435 | $26,520 | 4.16 | $101,225 | $18,870 | 5.36 | 4.3 → 6.0 |
| delta off | full 2021-01-01 → 2026-05-22 | 878 | $164,465 | $26,520 | 6.20 | $145,479 | $18,311 | 7.94 | 6.4 → 8.7 |
| as coded | H1 2021-01-01 → 2023-05-24 | 379 | $55,820 | $25,125 | 2.22 | $47,121 | $17,055 | 2.76 | – |
| as coded | H2 2023-05-25 → 2026-05-22 | 496 | $125,050 | $26,700 | 4.68 | $109,599 | $19,214 | 5.70 | – |
| as coded | full 2021-01-01 → 2026-05-22 | 875 | $180,870 | $26,700 | 6.77 | $155,234 | $18,619 | 8.34 | – |

### Tradable versions (MultiCharts-native costs per NQ-equivalent)

| sizing | net H1 | net/DD H1 | net H2 | net/DD H2 | net H1+H2 | net/DD H1+H2 | net holdout | net/DD holdout | mean contracts | skipped trades |
|---|---|---|---|---|---|---|---|---|---|---|
| fixed 1 NQ | $47,219 | 1.85 | $101,614 | 3.74 | $148,833 | 5.48 | -$15,397 | -0.38 | 1.00 | 0 |
| risk, MNQ steps (round to 0.1 NQ, min 0.1) | $40,477 | 2.16 | $89,826 | 4.83 | $130,303 | 6.95 | -$8,531 | -0.52 | 0.97 | 0 |
| ewma20, MNQ steps | $56,963 | 2.47 | $85,843 | 3.96 | $142,806 | 6.18 | -$4,628 | -0.26 | 0.97 | 0 |
| risk, whole NQ: floor($2,500 / stop $), skip if 0 | $31,720 | 2.32 | $68,792 | 5.72 | $100,512 | 7.36 | -$1,841 | -0.39 | 1.22 | 381 |
| risk, whole NQ: floor($3,000 / stop $), skip if 0 | $38,198 | 1.97 | $77,517 | 4.62 | $115,715 | 5.97 | -$4,335 | -0.59 | 1.35 | 253 |
| risk, whole NQ: floor($4,000 / stop $), skip if 0 | $73,950 | 2.65 | $108,868 | 3.81 | $182,818 | 6.39 | -$9,232 | -0.49 | 1.69 | 106 |
| risk, whole NQ: floor($5,000 / stop $), skip if 0 | $76,611 | 2.11 | $184,851 | 4.96 | $261,462 | 7.02 | -$10,934 | -0.38 | 2.10 | 51 |
| risk, whole NQ: floor($10,000 / stop $), skip if 0 | $178,380 | 2.21 | $405,993 | 4.97 | $584,373 | 7.16 | -$38,238 | -0.54 | 4.46 | 2 |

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
