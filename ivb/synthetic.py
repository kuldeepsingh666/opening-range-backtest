"""Made-up 1-minute bars, so the whole pipeline runs without the licensed market data.

The prices are a random walk with no edge in it. They show that the code works; they say nothing about the
strategy. Any profit or loss on them is luck.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import EXCH_TZ, TICK, Bars, build_bars


def minute_bars(sessions: int = 250, seed: int = 1, start: str = "2024-01-02", price: float = 17_000.0) -> pd.DataFrame:
    """1-minute OHLCV for weekday sessions, 08:00-15:15 Chicago time, indexed by UTC open time."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, periods=sessions)
    per_day = 435
    vol = 6.0 * np.exp(rng.normal(0, 0.35, sessions)).repeat(per_day)      # points per minute, varies by day
    close = price + np.cumsum(rng.normal(0, 1, sessions * per_day) * vol)
    close = np.round(close / TICK) * TICK
    open_ = np.r_[price, close[:-1]]
    up, down = (np.round(np.abs(rng.normal(0, 0.5, len(close))) * vol / TICK) * TICK for _ in range(2))
    index = pd.DatetimeIndex(np.concatenate([
        pd.date_range(f"{d:%Y-%m-%d} 08:00", periods=per_day, freq="min", tz=EXCH_TZ).tz_convert("UTC") for d in days]))
    return pd.DataFrame({
        "open": open_, "high": np.maximum(open_, close) + up, "low": np.minimum(open_, close) - down,
        "close": close, "volume": rng.integers(200, 3000, len(close)),
    }, index=index)


def bars(sessions: int = 250, seed: int = 1, tf: int = 5) -> Bars:
    return build_bars(minute_bars(sessions, seed), sw=[], tf=tf)
