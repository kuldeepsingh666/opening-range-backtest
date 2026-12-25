# 01 · Re-making the IVB model on NQ5

Sources: *IVB Model: Institutional Validation Report* (**PDF 1**), *Fabio IVB Model: The Institutional Protocol*
(**PDF 2**, the same report plus the EasyLanguage source), and Conti's companion video *How to IMPROVE FaberVaale
Strategy* (youtu.be/wm6XQFw1GHI, 2026-05-25). The documents belong to their authors and aren't in this repository.
Data: NQ.n.0 from Databento, 2020-10-01 → 2026-09-09. "NQ5" below is the local folder that holds it.

## The short version

- **The port reproduces the published backtest.**
  - The PDFs' window is 2021-01-01 → 2026-04-16. NQ5 started on 2021-09-12, so the eight missing months were
    fetched from Databento (`fetch_gap.py`, $1.21, NQ.n.0 1-minute bars 2020-10-01 → 2021-09-12).
  - Same window, same code, 1 contract, no costs:

    | | PDF (MultiCharts) | this port |
    |---|---|---|
    | net profit | $165,715 | **$166,590** (+0.5 %) |
    | trades | 823 | 852 (+3.5 %) |
    | winners | 58.32 % | 57.98 % |
    | profit factor | 1.31 | 1.29 |
    | average win / loss | $1,474 / −$1,580 | $1,494 / −$1,596 |
    | annual rate of return | 31.38 % | 31.51 % |
    | max strategy drawdown | $25,295 | $26,700 |
  - **Exact matches:**
    - largest winner **$9,825** (2025-04-09, a target fill) and largest loser **−$8,525** (2025-04-07, a 15:00 ET
      exit);
    - after MultiCharts' costs, **$9,811** and **−$8,544**, the numbers printed in PDF §08;
    - 12 consecutive winners.
  - **Against the video's MultiCharts runs:**
    - delta-free first half: $54,030 with a $24,960 drawdown, against "$54,000"/"$55,000" and $25,000;
    - delta-free second half: $110,435 / $26,520, against $115,000 / $26,500;
    - with the delta, to the video's date: $180,870, against $182,000.
- **The model that produced the numbers is PDF 2's code, not PDF 1's description.**
  - PDF 1 describes a buy stop resting at the range high, 2 %-of-$500k sizing, an "ATR filter risk 2 %" and a
    $5.20 fee. None of the last three exists in PDF 2's source; the fee reappears only as the cost load of the
    PDF's Python bootstrap (used the same way in report 02).
  - The printed results come from PDF 2's source: enter on a 5-minute *close* above the range, fixed 1 contract,
    bar-delta filter ≥ 200. The results say so themselves: "Max # Contracts Held: 1".
  - Run literally, PDF 1's buy-stop version gives a $12,455 largest winner, not $9,825.
- **The clock is Chicago.**
  - PDF 2's prose says "08:30 to 09:00 NY time", but the inputs are in exchange time. The range is therefore
    09:30-10:00 New York and the flat time 15:00 New York, as PDF 1 and the video both say ("8:35 Chicago time is
    9:35 New York time").
  - Read as New York time, the same code loses money.
- **What is left over is the delta filter.** MultiCharts builds `Upticks − Downticks` from its own feed; bar data
  can only approximate it.
  - The approximation explains the remaining gaps: 29 extra trades (the same 29 against the PDF and against the
    video), and a drawdown $1.4k deeper.
  - Across proxies and thresholds, the published figures sit inside the spread, but no single proxy matches every
    statistic (table below).
  - The default here, the tick rule on 1-minute bars, reproduces the effect the video measured for the filter:
    +$14.6k vs +$15k on the second half.
- **Since publication the model has lost money.**
  - After the video (2026-05-26 → 2026-09-09): 43 trades, **−$20,515**, profit factor 0.67.
  - Its drawdown ($41.0k) is the deepest of the sample.
  - The volatility-sizing report (03) shows how much of that sizing would have saved.

## What was built

`ivb/strategy.py` ports PDF 2's appendix line by line; `ivb/data.py` puts the bars on MultiCharts' clock.

| published input | value | meaning here |
|---|---|---|
| ORB_Start_H_NY / _M_NY, ORB_Dur_Min | 8, 30, 30 | bars *closing* 08:35 … 09:00 CT (09:30-10:00 ET) build the range |
| Trade_End_H_NY / _M_NY | 14, 0 | entries on bars closing 09:05 … 14:00 CT; flat on the close of the first bar ≥ 14:00 CT |
| TP_RR_Ratio | 1.0 | target = entry + 1.0 × (entry − range low); stop = range low |
| Num_Contracts | 1 | one NQ ($20/point) |
| DeltaThreshold, UseCumulativeDelta | 200, false | the breakout bar's `Upticks − Downticks` must be ≥ 200 |
| chart | NQ 5 min (Data 2, NQ 30 min, is loaded but never referenced by the code) | Databento 1-minute bars aggregated to 5 minutes, stamped at the bar's close |

MultiCharts' order handling is reproduced as it is, quirks included (each is a unit test in `tests/test_strategy.py`):

- **The bar after the entry is unprotected.** The TP/SL block runs *before* the entry block, so exits are first
  sent one bar after the entry. A bar that opens through a level fills at its open.
- **Early-close holidays exit the next evening.** The EOD exit waits for the first bar with `Time ≥ 1400`. On
  early-close holidays that is the 17:05 evening bar ({eod_evening} trades).
- **A 14:00 entry is held overnight.** An entry *on* the 14:00 bar is held to the next day's 14:00 bar, with its
  TP/SL switched off at midnight ({n14} trades).
- **A breakout that fails the delta test does not use up the day.** A later bar can still enter.
- **Same-bar TP and SL fall back on MultiCharts' rule.** When both are touched in one bar, the Open → nearer
  extreme → farther extreme rule decides. A 1-minute bar magnifier changes nothing here: no bar ever touches both.
- **Costs** are MultiCharts-native: $4.50 per contract per side, plus $5 slippage per *market or stop* fill;
  limit fills (targets) are not slipped. This is what makes the PDF's cost-adjusted extremes come out to the
  dollar.

## The numbers against the PDF

Both runs cover 2021-01-01 → 2026-04-16: 1 contract, no costs, $100k initial capital (as in the PDF).

{compare_tbl}

The six biggest trades of the window (the first winner and first loser are the PDF's printed extremes):

{tops_tbl}

## MultiCharts Strategy Performance Summary and Total Trade Analysis (as coded)

{mc_tbl}

{tta_tbl}

![equity](figs/equity_detailed_as_coded.png)

![run-up and drawdown](figs/runup_drawdown_as_coded.png)

## Why the remaining numbers differ

1. **The delta proxy.** Every choice gives the exact extremes and within a few percent of the published totals,
   but none is MultiCharts' own `Upticks − Downticks`.

{sens_tbl}

   - **One trade explains most of the drawdown gap.** The published max strategy drawdown ($25,295) runs from
     2025-04-07 to 2025-04-09. Its first and last trades are the PDF's exact largest loser and largest winner. So
     the only trade that can differ is the one in between, 2025-04-08 (−$4,455 here): MultiCharts' delta must have
     treated that morning differently.
   - **Without the delta**, this port matches the video's drawdown ($26,520 vs $26,500).
2. **Percentages carry the same small differences.** Drawdown % is measured against capital plus the profit
   accumulated so far.
3. **Definitions the PDFs don't print**, inferred and flagged in `ivb/metrics.py`:
   - *Select* profit drops winners more than 1 SD above the average winner and losers more than 1 SD below the
     average loser. The PDF's ratios imply 0.97 and 0.94 SD; the "3 SD" rule of thumb keeps about 97 % of both.
   - Bars in a trade count both the entry and the exit bar.
   - *Buy & hold* is capital × the price return. The PDF's $67,059 is consistent with that on a back-adjusted
     series; one NQ held would be about $200k.
4. **Arithmetic slips in the PDFs' own commentary.**
   - "Monthly t-stat of order 2.4": the PDF's own monthly mean and SD over 64 months give 3.27.
   - The shuffled drawdown is called both "near the optimistic end" and "close to the median" of the
     permutations; here it sits at the 16th percentile, the optimistic side (report 02).

## The companion video's numbers

The video splits the sample on 2023-05-25 and runs "from 2021 to today" (published 2026-05-25).

{video_tbl}

- **First half, delta-free:** $54.0k with a $24,960 drawdown, against the video's "$54,000"/"$55,000" and
  $25,000.
- **Second half:** $110.4k against $115k, and the drawdown to within $20.
- **The delta filter's effect:**
  - second half: +$14.6k (+13 %) here; the video's runs imply +$15k;
  - first half: +$1.8k here, −$2-3k in the video;
  - the video concluded it adds nothing structural.

## PDF 1's version, and the video's side checks

{var_tbl}

- **PDF 1's buy stop is a different strategy.** It is profitable, but it is not what produced the published
  numbers.
- **The video's claims about the variants reproduce:**
  - the short leg alone has no real edge (PF 1.03);
  - adding it does not break the long leg;
  - removing trades when the trend is down *lowers* net profit ($166.6k → $125.1k): the model also makes money in
    down-trends.
- **The 1-minute bar magnifier changes nothing.**
- **Requiring limits to trade one tick through** costs about $9k.

## Year by year

{yr_tbl}

## After the PDF and after the video (true out-of-sample)

{oos_tbl}

![all data](figs/equity_detailed_as_coded_all.png)

- **These months are untouched.** Nothing in this port or in the publications was chosen on them.
- **They went badly.** Four months with the deepest drawdown of the sample.
- **Not yet a statistical break.** It is about the 76th percentile of what the PDF-period trades imply for a
  drawdown (report 02).

Re-run: `python3 reproduce.py` (≈15 s). The trade lists it writes hold prices and stay out of git.
Data: NQ5 plus the gap fetched by `fetch_gap.py`.
