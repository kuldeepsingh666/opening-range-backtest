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
  early-close holidays that is the 17:05 evening bar (13 trades).
- **A 14:00 entry is held overnight.** An entry *on* the 14:00 bar is held to the next day's 14:00 bar, with its
  TP/SL switched off at midnight (2 trades).
- **A breakout that fails the delta test does not use up the day.** A later bar can still enter.
- **Same-bar TP and SL fall back on MultiCharts' rule.** When both are touched in one bar, the Open → nearer
  extreme → farther extreme rule decides. A 1-minute bar magnifier changes nothing here: no bar ever touches both.
- **Costs** are MultiCharts-native: $4.50 per contract per side, plus $5 slippage per *market or stop* fill;
  limit fills (targets) are not slipped. This is what makes the PDF's cost-adjusted extremes come out to the
  dollar.

## The numbers against the PDF

Both runs cover 2021-01-01 → 2026-04-16: 1 contract, no costs, $100k initial capital (as in the PDF).

|  | PDF (MultiCharts, 2021-01-01 → 2026-04-16) | this port, as coded, 1-min tick delta (same window) | as coded, 1-s tick delta | delta off |
|---|---|---|---|---|
| Total # of Trades | 823 | 852 | 847 | 855 |
| Trades per year | 155.9 | 161.2 | 160.2 | 161.7 |
| Net Profit | $165,715.00 | $166,590.00 | $153,700.00 | $156,510.00 |
| Net Profit per year | $31,385 | $31,511 | $29,072 | $29,604 |
| Gross Profit | $707,715.00 | $738,005.00 | $726,440.00 | $735,395.00 |
| Gross Loss | ($542,000.00) | ($571,415.00) | ($572,740.00) | ($578,885.00) |
| Profit Factor | 1.31 | 1.29 | 1.27 | 1.27 |
| Adjusted Profit Factor | 1.18 | 1.17 | 1.15 | 1.15 |
| Select Profit Factor | 1.42 | 1.39 | 1.34 | 1.34 |
| Percent Profitable | 58.32% | 57.98% | 57.73% | 57.89% |
| Avg Trade | $201.35 | $195.53 | $181.46 | $183.05 |
| Average Winning Trade | $1,474.41 | $1,493.94 | $1,485.56 | $1,485.65 |
| Average Losing Trade | ($1,580.17) | ($1,596.13) | ($1,599.83) | ($1,608.01) |
| Ratio Avg Win / Avg Loss | 0.93 | 0.94 | 0.93 | 0.92 |
| Largest Winning Trade | $9,825.00 | $9,825.00 | $9,825.00 | $9,825.00 |
| Largest Losing Trade | ($8,525.00) | ($8,525.00) | ($8,525.00) | ($8,525.00) |
| Max Strategy Drawdown | ($25,295.00) | ($26,700.00) | ($26,840.00) | ($26,520.00) |
| Max Close To Close Drawdown | ($22,215.00) | ($23,190.00) | ($25,065.00) | ($23,190.00) |
| Return on Max Strategy Drawdown | 6.55 | 6.24 | 5.73 | 5.90 |
| Annual Rate of Return | 31.38% | 31.51% | 29.07% | 29.60% |
| Avg Monthly Return | $2,589.30 | $2,602.97 | $2,401.56 | $2,445.47 |
| Monthly Return StDev | $6,340.09 | $6,561.11 | $6,615.53 | $6,463.64 |
| Sharpe (monthly x sqrt 12) | 1.41 | 1.37 | 1.26 | 1.31 |
| Avg # Bars in All Trades | 37 | 36.71 | 36.64 | 36.62 |
| Avg # Bars in Winning Trades | 39.60 | 39.48 | 39.48 | 39.44 |
| Avg # Bars in Losing Trades | 33.40 | 32.90 | 32.76 | 32.73 |
| Avg # Bars Between All Trades | 418.60 | 403.06 | 405.73 | 401.62 |
| Max Consecutive Winners | 12 | 12 | 12 | 12 |
| Max Consecutive Losers | 5 | 6 | 5 | 6 |
| Avg Consecutive Winners | 2.39 | 2.32 | 2.31 | 2.32 |
| Avg Consecutive Losers | 1.71 | 1.69 | 1.70 | 1.70 |

The six biggest trades of the window (the first winner and first loser are the PDF's printed extremes):

|  | entry (CT) | exit (CT) | exit | stop dist (pts) | P&L |
|---|---|---|---|---|---|
| largest winner | 2025-04-09 12:05 | 2025-04-09 12:25 | TP | 491.25 | $9,825 |
| largest winner | 2022-02-24 09:15 | 2022-02-24 12:55 | TP | 320.25 | $6,405 |
| largest winner | 2022-03-28 14:00 | 2022-03-29 14:00 | EOD | 189.50 | $5,640 |
| largest loser | 2025-04-07 09:15 | 2025-04-07 14:00 | EOD | 1,284.00 | -$8,525 |
| largest loser | 2025-11-19 09:05 | 2025-11-19 11:35 | SL | 350.50 | -$7,010 |
| largest loser | 2025-01-27 09:30 | 2025-01-27 13:55 | SL | 258.50 | -$5,170 |

## MultiCharts Strategy Performance Summary and Total Trade Analysis (as coded)

| Strategy Performance Summary | this port (as coded) | PDF |
|---|---|---|
| Net Profit | $166,590.00 | $165,715.00 |
| Gross Profit | $738,005.00 | $707,715.00 |
| Gross Loss | ($571,415.00) | ($542,000.00) |
| Adjusted Net Profit | $103,185.36 | $104,147.13 |
| Adjusted Gross Profit | $704,800.59 | $675,412.38 |
| Adjusted Gross Loss | ($601,615.22) | ($571,265.25) |
| Select Net Profit | $143,315.00 | $146,480.00 |
| Select Gross Profit | $509,615.00 | $499,105.00 |
| Select Gross Loss | ($366,300.00) | ($352,625.00) |
| Account Size Required | $23,190.00 | $22,215.00 |
| Return on Account | 718.37% | 745.96% |
| Return on Initial Capital | 166.59% | 165.72% |
| Max Strategy Drawdown | ($26,700.00) | ($25,295.00) |
| Max Strategy Drawdown (%) | (19.02%) | (17.63%) |
| Max Close To Close Drawdown | ($23,190.00) | ($22,215.00) |
| Max Close To Close Drawdown (%) | (17.57%) | (16.55%) |
| Return on Max Strategy Drawdown | 6.24 | 6.55 |
| Profit Factor | 1.29 | 1.31 |
| Adjusted Profit Factor | 1.17 | 1.18 |
| Select Profit Factor | 1.39 | 1.42 |
| Max # Contracts Held | 1.00 | 1 |
| Slippage Paid | $0.00 | $0.00 |
| Commission Paid | $0.00 | $0.00 |
| Annual Rate of Return | 31.51% | 31.38% |
| Monthly Rate of Return | 2.63% | 2.62% |
| Buy & Hold Return | $64,551.49 | $67,059.10 |
| Avg Monthly Return | $2,602.97 | $2,589.30 |
| Monthly Return StDev | $6,561.11 | $6,340.09 |
| Total # of Trades | 852 | 823 |
| Percent Profitable | 57.98% | 58.32% |

| Total Trade Analysis | this port (as coded) | PDF |
|---|---|---|
| Total # of Trades | 852 | 823 |
| Number Winning Trades | 494 | 480 |
| Number Losing Trades | 358 | 343 |
| Number Even Trades | 0 | 0 |
| Percent Profitable | 57.98% | 58.32% |
| Avg Trade | $195.53 | $201.35 |
| Average Winning Trade | $1,493.94 | $1,474.41 |
| Average Losing Trade | ($1,596.13) | ($1,580.17) |
| Ratio Avg Win / Avg Loss | 0.94 | 0.93 |
| Largest Winning Trade | $9,825.00 | $9,825.00 |
| Largest Losing Trade | ($8,525.00) | ($8,525.00) |
| Avg # Bars in All Trades | 36.71 | 37 |
| Avg # Bars in Winning Trades | 39.48 | 39.60 |
| Avg # Bars in Losing Trades | 32.90 | 33.40 |
| Avg # Bars Between All Trades | 403.06 | 418.60 |
| Avg # Bars Before Winning Trades | 391.75 | n/a |
| Avg # Bars Before Losing Trades | 418.64 | n/a |
| Max Consecutive Winners | 12 | 12 |
| Max Consecutive Losers | 6 | 5 |
| Avg Consecutive Winners | 2.32 | 2.39 |
| Avg Consecutive Losers | 1.69 | 1.71 |

![equity](figs/equity_detailed_as_coded.png)

![run-up and drawdown](figs/runup_drawdown_as_coded.png)

## Why the remaining numbers differ

1. **The delta proxy.** Every choice gives the exact extremes and within a few percent of the published totals,
   but none is MultiCharts' own `Upticks − Downticks`.

   | delta proxy and threshold | trades | net | win | PF | max strat DD | max close-to-close DD | max losing streak |
   |---|---|---|---|---|---|---|---|
   | tick1m ≥ 200 (as coded) | 852 | $166,590 | 57.98% | 1.29 | $26,700 | $23,190 | 6 |
   | tick1m ≥ 600 | 844 | $160,195 | 58.06% | 1.28 | $27,850 | $24,300 | 5 |
   | tick1m ≥ 1000 | 829 | $172,010 | 58.50% | 1.31 | $26,520 | $23,930 | 5 |
   | tick1s ≥ 200 | 847 | $153,700 | 57.73% | 1.27 | $26,840 | $25,065 | 5 |
   | tick1s ≥ 600 | 794 | $150,180 | 58.69% | 1.28 | $27,130 | $25,070 | 6 |
   | tick1s ≥ 1000 | 704 | $143,425 | 59.66% | 1.32 | $25,585 | $21,090 | 6 |
   | clv1m ≥ 200 | 849 | $163,145 | 57.83% | 1.28 | $27,000 | $23,450 | 6 |
   | clv1m ≥ 600 | 827 | $166,935 | 58.16% | 1.30 | $29,660 | $26,110 | 7 |
   | clv1m ≥ 1000 | 795 | $173,085 | 58.62% | 1.32 | $26,520 | $22,865 | 7 |
   | delta off | 855 | $156,510 | 57.89% | 1.27 | $26,520 | $23,190 | 6 |
   | **PDF (MultiCharts)** | 823 | $165,715 | 58.32% | 1.31 | $25,295 | $22,215 | 5 |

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

| window | trades | net | max strategy DD | net / DD | PF | video net | video DD | video net / DD |
|---|---|---|---|---|---|---|---|---|
| full run to the video, delta on | 875 | $180,870 | $26,700 | 6.77 | 1.31 | $182,000 | $25,300 | 7.2 |
| full run to the video, delta off | 878 | $164,465 | $26,520 | 6.20 | 1.28 | $170,000 | $26,500 | – |
| 1st half 2021-01-01 → 2023-05-24, delta off | 379 | $54,030 | $24,960 | 2.16 | 1.22 | $55,000 | $25,000 | 2.0 |
| 1st half, delta on | 379 | $55,820 | $25,125 | 2.22 | 1.22 | $52,000 | – | – |
| 2nd half 2023-05-25 → 2026-05-22, delta off | 499 | $110,435 | $26,520 | 4.16 | 1.32 | $115,000 | $26,500 | 4.3 |
| 2nd half, delta on | 496 | $125,050 | $26,700 | 4.68 | 1.37 | – | – | – |

- **First half, delta-free:** $54.0k with a $24,960 drawdown, against the video's "$54,000"/"$55,000" and
  $25,000.
- **Second half:** $110.4k against $115k, and the drawdown to within $20.
- **The delta filter's effect:**
  - second half: +$14.6k (+13 %) here; the video's runs imply +$15k;
  - first half: +$1.8k here, −$2-3k in the video;
  - the video concluded it adds nothing structural.

## PDF 1's version, and the video's side checks

| variant (2021-01-01 → 2026-04-16) | trades | net | win | PF | avg trade | largest win | largest loss | max strat DD | net / DD |
|---|---|---|---|---|---|---|---|---|---|
| as coded: delta = 1-minute tick rule ≥ 200 | 852 | $166,590 | 58.0% | 1.29 | $196 | $9,825 | -$8,525 | $26,700 | 6.24 |
| delta = 1-second tick rule ≥ 200 | 847 | $153,700 | 57.7% | 1.27 | $181 | $9,825 | -$8,525 | $26,840 | 5.73 |
| delta = 1-minute close-location x volume ≥ 200 | 849 | $163,145 | 57.8% | 1.28 | $192 | $9,825 | -$8,525 | $27,000 | 6.04 |
| delta off (video's base) | 855 | $156,510 | 57.9% | 1.27 | $183 | $9,825 | -$8,525 | $26,520 | 5.90 |
| as coded + 1-minute bar magnifier | 852 | $166,590 | 58.0% | 1.29 | $196 | $9,825 | -$8,525 | $26,700 | 6.24 |
| as coded, limits must trade 1 tick through | 852 | $157,450 | 57.6% | 1.27 | $185 | $9,825 | -$8,525 | $26,700 | 5.90 |
| PDF 1's description: buy stop at ORB high, no delta | 906 | $201,840 | 58.7% | 1.35 | $223 | $12,455 | -$7,040 | $22,525 | 8.96 |
| video: long + mirrored short | 1638 | $187,985 | 53.4% | 1.15 | $115 | $9,825 | -$8,525 | $33,980 | 5.53 |
| video: short leg only | 789 | $18,370 | 48.3% | 1.03 | $23 | $6,855 | -$7,035 | $43,110 | 0.43 |
| video: long only when prior close > 50-day SMA | 544 | $125,060 | 59.6% | 1.43 | $230 | $5,640 | -$5,170 | $20,855 | 6.00 |
| chart in New York time (ORB 08:30-09:00 ET), delta off | 1072 | -$8,915 | 50.6% | 0.99 | -$8 | $7,255 | -$4,115 | $41,280 | -0.22 |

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

|  | year | trades | net | win | PF | avg trade | avg stop (pts) |
|---|---|---|---|---|---|---|---|
| as coded | 2021 | 158 | $29,700 | 60.8% | 1.39 | $188 | 99 |
| as coded | 2022 | 153 | $17,325 | 53.6% | 1.13 | $113 | 143 |
| as coded | 2023 | 162 | $31,390 | 60.5% | 1.34 | $194 | 94 |
| as coded | 2024 | 171 | $21,685 | 52.0% | 1.19 | $127 | 107 |
| as coded | 2025 | 166 | $45,035 | 62.0% | 1.35 | $271 | 155 |
| as coded | 2026 | 108 | $15,220 | 55.6% | 1.14 | $141 | 213 |
| delta off | 2021 | 158 | $31,165 | 61.4% | 1.42 | $197 | 98 |
| delta off | 2022 | 153 | $14,030 | 52.9% | 1.11 | $92 | 143 |
| delta off | 2023 | 163 | $28,770 | 60.1% | 1.30 | $177 | 93 |
| delta off | 2024 | 172 | $21,395 | 52.3% | 1.19 | $124 | 106 |
| delta off | 2025 | 166 | $38,925 | 62.0% | 1.30 | $234 | 155 |
| delta off | 2026 | 109 | $15,575 | 54.1% | 1.14 | $143 | 210 |

## After the PDF and after the video (true out-of-sample)

| window |  | trades | net | win | PF | avg trade | max strat DD |
|---|---|---|---|---|---|---|---|
| after the PDF: 2026-04-16 → 2026-09-09 | as coded | 66 | -$6,235 | 51.5% | 0.92 | -$94 | $40,995 |
| after the PDF: 2026-04-16 → 2026-09-09 | delta off | 66 | -$6,650 | 50.0% | 0.92 | -$101 | $40,260 |
| after the video: 2026-05-26 → 2026-09-09 | as coded | 43 | -$20,515 | 46.5% | 0.67 | -$477 | $40,995 |
| after the video: 2026-05-26 → 2026-09-09 | delta off | 43 | -$14,605 | 46.5% | 0.76 | -$340 | $40,260 |

![all data](figs/equity_detailed_as_coded_all.png)

- **These months are untouched.** Nothing in this port or in the publications was chosen on them.
- **They went badly.** Four months with the deepest drawdown of the sample.
- **Not yet a statistical break.** It is about the 76th percentile of what the PDF-period trades imply for a
  drawdown (report 02).

Re-run: `python3 reproduce.py` (≈15 s). The trade lists it writes hold prices and stay out of git.
Data: NQ5 plus the gap fetched by `fetch_gap.py`.
