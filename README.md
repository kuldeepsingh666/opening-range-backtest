# Opening-range backtest

A published day-trading strategy for Nasdaq futures, rebuilt from its code and tested past the end of its own backtest.

**The backtest held up. Then the strategy lost money.**

| One contract, no costs | Published | This copy |
| --- | --- | --- |
| Net result, January 2021 to April 2026 | $165,715 | $166,590 |
| Trades | 823 | 852 |
| Winners | 58.3% | 58.0% |
| Largest win and loss | $9,825 and −$8,525 | $9,825 and −$8,525 |
| Net result after the published test, to September 2026 | | −$6,235 |

- **The published result is real, but small.** After costs the average trade made $178, with a 95% range of $53 to $304.
- **The months since then lost money.** They hold only 66 trades, so they don't show that the strategy has stopped working.
- **Sizing by risk makes the falls smaller.** It doesn't clearly improve the return for the risk.

The details are in [the findings](reports/README.md) and the three reports: [the copy against the original](reports/01_reproduction.md), [the statistics](reports/02_validation.md) and [position sizing](reports/03_vol_sizing.md).

## The page

The page in `site/` shows the results and lets a visitor change the period, the costs and the position size. It runs 10,000 random redraws of the trades in the browser to show how much could be luck. Visitors can run the same test on their own trades from a CSV file, which never leaves their browser.

```bash
python3 -m http.server -d site
```

Open http://localhost:8000. There is nothing to build and no server code, so any static host will do. To put it on GitHub Pages, set the source to "GitHub Actions" in Settings, then Pages, and run the "Publish the page" workflow.

## Run it without market data

The market data is licensed and isn't in this repository. The demo runs the same engine and statistics on made-up random prices:

```bash
pip install -e ".[dev]"
python3 demo.py
pytest
node --test tests/js/*.test.mjs
```

The tests that need the real data are skipped when it isn't there.

## Run it on the real data

You need one-minute NQ bars from [Databento](https://databento.com) for the continuous contract `NQ.n.0`, as a CSV file with the columns `time,open,high,low,close,volume`. Save it as `data/market/NQ_1m.csv`, or set `IVB_NQ5_DIR` to the folder that holds it. Git ignores `data/market/`.

```bash
pip install -e ".[reports,data]"
python3 reproduce.py                    # report 01
python3 validate.py                     # report 02
python3 vol_sizing.py                   # report 03
python3 scripts/export_site_data.py     # the page's data
```

`fetch_gap.py` downloads the months before September 2021 and shows the price first.

## How it works

```mermaid
flowchart LR
  D[One-minute prices, licensed] --> B[Five-minute bars on the exchange's clock]
  B --> S[Strategy engine]
  S --> R[Reports 01 to 03]
  S --> E[Export: month, result, size]
  E --> P[Page]
```

- **The engine** ([`ivb/strategy.py`](ivb/strategy.py)) follows the published code line by line, with the order handling of MultiCharts, the program it was written for. That includes its quirks, such as no stop on the bar after an entry. Each one has a test.
- **The statistics** exist twice: in Python for the reports, and in JavaScript for the page. The tests hold the JavaScript to the figures in the Python reports.
- **The export** ([`scripts/export_site_data.py`](scripts/export_site_data.py)) keeps each trade's month, result, number of slipped fills and relative size. It leaves out prices, days and times, and a test checks that no price files are in git.

| Folder | What it holds |
| --- | --- |
| `ivb/` | Engine, metrics, statistics, sizing and the made-up prices |
| `site/` | The page |
| `reports/` | Findings, reports and figures |
| `tests/` | Python tests, and JavaScript tests in `tests/js/` |

## Limits

- These are simulated trades on past prices. Nobody traded them, and this isn't advice.
- One filter compares buying and selling volume tick by tick. Here it's estimated from one-minute prices, which explains the 29 extra trades.
- The sample is five and a half years of a mostly rising market, and the strategy only buys.
- The random redraws show how much depends on which trades came up. They can't show whether the rules were picked because they fit the past.

The strategy, its code and its validation report were published by others. They are credited in [report 01](reports/01_reproduction.md).
