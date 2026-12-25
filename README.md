# Can you trust a published backtest?

[![CI](https://github.com/kuldeepsingh666/opening-range-backtest/actions/workflows/ci.yml/badge.svg)](https://github.com/kuldeepsingh666/opening-range-backtest/actions/workflows/ci.yml)

Someone published a day-trading strategy for Nasdaq futures with a report that says it made $165,715 on past prices. I rebuilt it from its code, checked the claim, and tested what the claim is worth.

**[Open the live page](https://kuldeepsingh666.github.io/opening-range-backtest/)** · **[Read the notebook](analysis.ipynb)** · [Reports](reports/README.md)

[![The live page: the running total climbs through the published test, then falls](site/share.png)](https://kuldeepsingh666.github.io/opening-range-backtest/)

## What I found

**The backtest held up. Then the strategy lost money.**

| Question | Answer |
| --- | --- |
| Can the result be reproduced? | Yes. The copy made $166,590, and its largest win and loss match to the dollar. |
| Could the profit be luck? | Unlikely, if this was the only idea tried. The average trade made $178 after costs, with a 95% range of $53 to $304. |
| Did it keep working? | It lost $7,439 over the next 66 trades. That happens about 11% of the time even if nothing has changed. |
| When will we know? | After roughly 700 more trades, which is more than four years. |
| Does sizing by risk help? | It makes the worst falls smaller. It doesn't clearly improve the return for the risk. |

## How it was tested

| Step | Method | Where |
| --- | --- | --- |
| Rebuild the strategy | Event-driven engine that follows the published code line by line, with a test for each quirk | [`ivb/strategy.py`](ivb/strategy.py) |
| Compare with the original | Same dates, same rules, figure by figure | [Report 01](reports/01_reproduction.md) |
| Is the average above zero? | Bootstrap by trade and by month, autocorrelation check | [Notebook, 3 and 4](analysis.ipynb) |
| How bad can it get? | Monte Carlo worst falls, shuffled trade order, higher costs | [Report 02](reports/02_validation.md) |
| Was it picked from many ideas? | Multiple-testing curve | [Notebook, 5](analysis.ipynb) |
| Did it last? | Months after the report as a hold-out, and a power analysis of how long proof takes | [Notebook, 6](analysis.ipynb) |
| Does position sizing help? | Plan fixed in advance, block bootstrap, comparison with two published papers | [Report 03](reports/03_vol_sizing.md) |

**Tools:** Python, pandas, NumPy, SciPy, Matplotlib, pytest, GitHub Actions. The page is plain JavaScript with its own statistics code, and the tests hold it to the same figures as the Python.

## Run it

You don't need any market data for this part:

```bash
pip install -e ".[dev,notebook]"
jupyter lab analysis.ipynb                 # the analysis, on the 918 trade results
python3 demo.py                            # the whole engine, on made-up prices
pytest && node --test tests/js/*.test.mjs
python3 -m http.server -d site             # the page, at http://localhost:8000
```

The tests that need the real data are skipped when it isn't there.

<details>
<summary>Rebuild everything from market data</summary>

The data is licensed and isn't in this repository. You need one-minute NQ bars from [Databento](https://databento.com) for the continuous contract `NQ.n.0`, as a CSV file with the columns `time,open,high,low,close,volume`. Save it as `data/market/NQ_1m.csv`, or set `IVB_NQ5_DIR` to the folder that holds it.

```bash
pip install -e ".[reports,data]"
python3 reproduce.py                    # report 01
python3 validate.py                     # report 02
python3 vol_sizing.py                   # report 03
python3 scripts/export_site_data.py     # the data for the page and the notebook
```

`fetch_gap.py` downloads the months before September 2021 and shows the price first.

</details>

## How it fits together

```mermaid
flowchart LR
  D[One-minute prices, licensed] --> B[Five-minute bars on the exchange's clock]
  B --> S[Strategy engine]
  S --> R[Reports 01 to 03]
  S --> E[Export: month, result, size]
  E --> N[Notebook]
  E --> P[Live page]
```

The export keeps each trade's month, result, number of slipped fills and relative size. It leaves out prices, days and times, and a test checks that no price files are in git.

| Folder | What it holds |
| --- | --- |
| `analysis.ipynb` | The analysis, start to finish |
| `ivb/` | Engine, metrics, statistics, sizing and the made-up prices |
| `reports/` | Findings, reports and figures |
| `site/` | The live page. GitHub Pages publishes it on every change to `main` |
| `tests/` | Python tests, and JavaScript tests in `tests/js/` |

## Limits

- These are simulated trades on past prices. Nobody traded them, and this isn't advice.
- One filter compares buying and selling volume tick by tick. Here it's estimated from one-minute prices, which explains the 29 extra trades.
- The sample is five and a half years of a mostly rising market, and the strategy only buys.
- Nobody outside knows how many versions were tried before the published one. That matters more than any test run on the winner.

The strategy, its code and its validation report were published by others. They are credited in [report 01](reports/01_reproduction.md).
