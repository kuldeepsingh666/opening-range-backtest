"""Write the results the website shows, without any market data.

    python3 scripts/export_site_data.py        reports/trades_as_coded.csv -> site/data/results.json

The trade list that ``reproduce.py`` writes holds prices, which are licensed and stay out of git. This keeps only
what the statistics need for each trade: the month, the profit or loss of one contract, how many of its fills pay
slippage, and its size under equal-dollar-risk sizing. There are no prices, stop distances, days or times.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "trades_as_coded.csv"
TARGET = ROOT / "site" / "data" / "results.json"

PUBLISHED_END = "2026-04-16"            # the published backtest ends before this day
SIZING_WINDOW = ("2021-01-04", "2026-05-23")   # sizes average one contract over this window (report 03)


def export(trades: pd.DataFrame) -> dict:
    day = pd.to_datetime(trades["day"])
    size = 1.0 / trades["risk_pts"]
    window = (day >= SIZING_WINDOW[0]) & (day < SIZING_WINDOW[1])
    size = size / size[window].mean()
    return {
        "published_trades": int((day < PUBLISHED_END).sum()),
        "columns": ["month", "pnl", "slipped_fills", "equal_risk_size"],
        "trades": [
            [f"{d:%Y-%m}", float(pnl), 1 if reason == "TP" else 2, round(float(w), 4)]
            for d, pnl, reason, w in zip(day, trades["gross"], trades["reason"], size, strict=True)
        ],
    }


def main() -> None:
    if not SOURCE.exists():
        sys.exit(f"{SOURCE.relative_to(ROOT)} is missing. Run reproduce.py first, which needs the market data.")
    data = export(pd.read_csv(SOURCE))
    rows = ",\n".join(json.dumps(row) for row in data.pop("trades"))
    head = json.dumps(data)[:-1]
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(f'{head}, "trades": [\n{rows}\n]}}\n')
    print(f"{TARGET.relative_to(ROOT)}: {len(data['columns'])} columns, {rows.count(chr(10)) + 1} trades")


if __name__ == "__main__":
    main()
