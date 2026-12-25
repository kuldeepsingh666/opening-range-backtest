"""NQ bars on MultiCharts' clock.

Prices
    Databento GLBX.MDP3 ``NQ.n.0`` 1-minute OHLCV, ``NQ_1m.csv`` in ``data/market/``: UTC, stamped at the
    bar's open, raw front-month prices (open-interest roll), 2021-09-12 .. 2026-09-09.

Clock
    MultiCharts stamps a bar with its *close* time in the chart's time zone. The IVB inputs (08:30 + 30 min,
    trade end 14:00) are exchange time, Chicago: "8:35 Chicago time is 9:35 New York time" (Conti's video,
    03:13). So the 5-minute bar covering 08:30-08:35 CT carries ``Time = 835``.

Rolls
    The front contract switches at 00:00 UTC on the dates in ``data/contract_switches.json``.
    That is 18:00/19:00 CT, never inside the
    09:30-15:00 ET trading window. The engine runs on an additively back-adjusted copy so that the rare
    position held across a switch books its true P&L; within a session the adjustment is a constant, so the
    opening-range logic is unchanged. Raw prices are kept for reporting (``raw = adjusted - adj``).

Delta
    EasyLanguage ``Upticks - Downticks`` is built by MultiCharts from ticks; bar data cannot reproduce it
    exactly. Three per-bar proxies:

    ``tick1m``  tick rule (with carry) on 1-minute closes x volume: each minute's volume counts as up or down
                volume by its close-to-close move. The default: on 2023-05-25 .. 2026-05-22, the half of the
                video's split that NQ5 fully covers, turning the delta filter on adds +$14,615 (+13.2 %) here
                against +$15,000 (+13 %) implied by the video's MultiCharts runs, which suggests MultiCharts built
                ``Upticks - Downticks`` from 1-minute data.
    ``tick1s``  tick rule on 1-second closes x volume, regular hours only (08:30-15:00 CT). Finer, but moves the
                result less like the video's. Bars it does not cover fall back to ``tick1m`` (counted in
                ``Bars.delta_fallback``).
    ``clv1m``   close-location value x volume on 1-minute bars.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NQ5_DIR = Path(os.environ.get("IVB_NQ5_DIR", ROOT / "data" / "market"))
DELTA1S = Path(os.environ.get("IVB_DELTA1S", NQ5_DIR / "NQ_delta1s_1m.parquet"))
SWITCHES = ROOT / "data" / "contract_switches.json"
CACHE = ROOT / "cache"
# bars NQ5 lacks, fetched by fetch_gap.py (2020-10-01 → 2021-09-12 22:00 UTC); read ahead of NQ_1m.csv if present
GAP_FILES = [NQ5_DIR / "NQ_1m_2020-10-01_2021-09-12.csv"]
DELTA1S_GAP = ROOT / "data" / "NQ_delta1s_1m_gap.parquet"   # 1-second delta for the gap's candidate bars

EXCH_TZ = "America/Chicago"
POINT_VALUE = 20.0  # NQ, $ per index point
TICK = 0.25
NS_MIN = 60_000_000_000


def _read_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df.set_index("time").sort_index()


def load_1m(refresh: bool = False) -> pd.DataFrame:
    """NQ 1-minute bars, UTC index at bar open: the gap files, then NQ5's NQ_1m.csv (which wins on overlap).

    Cached as parquet; the cache is rebuilt whenever a source file is newer than it.
    """
    cached = CACHE / "NQ_1m.parquet"
    sources = [f for f in GAP_FILES if f.exists()] + [NQ5_DIR / "NQ_1m.csv"]
    if cached.exists() and not refresh and all(f.stat().st_mtime < cached.stat().st_mtime for f in sources):
        return pd.read_parquet(cached)
    df = pd.concat([_read_csv(f) for f in sources])
    df = df[~df.index.duplicated(keep="last")].sort_index()
    CACHE.mkdir(exist_ok=True)
    df.to_parquet(cached)
    return df


def switches(path: Path = SWITCHES) -> list[pd.Timestamp]:
    """00:00 UTC contract-switch times of NQ.n.0."""
    return [pd.Timestamp(day, tz="UTC") for day in json.loads(path.read_text())]


def roll_adjustment(t_ns: np.ndarray, o: np.ndarray, c: np.ndarray,
                    sw: list[pd.Timestamp]) -> tuple[np.ndarray, pd.DataFrame]:
    """Additive back-adjustment: gap = first open at/after the switch minus the previous close."""
    adj = np.zeros(len(t_ns))
    rows = []
    for s in sw:
        i = int(np.searchsorted(t_ns, s.value))
        if i <= 0 or i >= len(t_ns):
            continue
        gap = o[i] - c[i - 1]
        adj[:i] += gap
        rows.append({"switch": s, "gap": gap})
    return adj, pd.DataFrame(rows, columns=["switch", "gap"])


def tick_sign(c: np.ndarray) -> np.ndarray:
    """Tick rule with carry: +1 on an up move, -1 on a down move, previous sign on no change."""
    s = np.zeros(len(c))
    d = np.diff(c)
    last = 0.0
    for k in range(len(d)):
        if d[k] > 0:
            last = 1.0
        elif d[k] < 0:
            last = -1.0
        s[k + 1] = last
    return s


@dataclass
class Bars:
    """Chart bars (MultiCharts clock) plus the 1-minute bars inside each, all back-adjusted."""

    tf: int
    t: pd.DatetimeIndex          # bar close time, exchange time zone (MultiCharts Date/Time)
    ymd: np.ndarray              # Date as yyyymmdd
    hhmm: np.ndarray             # Time as hhmm
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    adj: np.ndarray              # additive roll adjustment; raw price = adjusted - adj
    delta: dict[str, np.ndarray]
    delta_fallback: np.ndarray   # True where tick1s had no 1-second coverage and tick1m was used
    m_lo: np.ndarray             # 1-minute rows of bar i are m_lo[i]:m_hi[i]
    m_hi: np.ndarray
    m_o: np.ndarray
    m_h: np.ndarray
    m_l: np.ndarray
    m_c: np.ndarray
    m_t: pd.DatetimeIndex        # 1-minute bar open time, exchange tz
    m_adj: np.ndarray
    rolls: pd.DataFrame = field(default_factory=pd.DataFrame)

    def __len__(self) -> int:
        return len(self.c)

    def index_at(self, ts) -> int:
        """First bar whose close time is at or after ``ts``."""
        ts = pd.Timestamp(ts)
        if ts.tzinfo is None:
            ts = ts.tz_localize(EXCH_TZ)
        return int(self.t.searchsorted(ts))


@lru_cache(maxsize=4)
def load_bars(tf: int = 5) -> Bars:
    """Chart bars from the licensed files on disk (see ``NQ5_DIR``)."""
    return build_bars(load_1m(), switches(), load_delta_1s(), tf)


def load_delta_1s() -> pd.Series | None:
    """1-second tick-rule delta summed per minute, or None when the file isn't there."""
    parts = [pd.read_parquet(f)["delta_1s"] for f in (DELTA1S_GAP, DELTA1S) if f.exists()]
    if not parts:
        return None
    d1s = pd.concat(parts)
    return d1s[~d1s.index.duplicated(keep="last")].sort_index()


def build_bars(m: pd.DataFrame, sw: list[pd.Timestamp], d1s: pd.Series | None = None, tf: int = 5) -> Bars:
    """``tf``-minute chart bars from 1-minute OHLCV indexed by UTC open time.

    Without ``d1s`` every bar's ``tick1s`` delta falls back to ``tick1m`` and is flagged in ``delta_fallback``.
    """
    m = m.set_axis(pd.DatetimeIndex(m.index).as_unit("ns"))     # the clock arithmetic below is in nanoseconds
    t1 = m.index.asi8
    o1, h1, l1, c1 = (m[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    v1 = m["volume"].to_numpy(float)
    adj1, rolls = roll_adjustment(t1, o1, c1, sw)
    ao1, ah1, al1, ac1 = o1 + adj1, h1 + adj1, l1 + adj1, c1 + adj1

    bucket = (t1 // (tf * NS_MIN)) * (tf * NS_MIN)
    starts = np.r_[0, np.flatnonzero(np.diff(bucket)) + 1]
    ends = np.r_[starts[1:], len(t1)]
    close_ns = bucket[starts] + tf * NS_MIN
    t = pd.DatetimeIndex(close_ns, tz="UTC").tz_convert(EXCH_TZ)

    # delta proxies, per 1-minute bar then summed into the chart bar
    d_tick1m = v1 * tick_sign(c1)
    rng = h1 - l1
    with np.errstate(invalid="ignore", divide="ignore"):
        d_clv1m = np.where(rng > 0, v1 * (2.0 * c1 - h1 - l1) / rng, 0.0)
    if d1s is None:
        d1s_1m = np.full(len(m), np.nan)
    else:
        d1s_1m = d1s.set_axis(pd.DatetimeIndex(d1s.index).as_unit("ns")).reindex(m.index).to_numpy(float)
    covered = np.isfinite(d1s_1m)
    tick1s = np.add.reduceat(np.where(covered, d1s_1m, 0.0), starts)
    n_cov = np.add.reduceat(covered.astype(int), starts)
    tick1m = np.add.reduceat(d_tick1m, starts)
    fallback = n_cov == 0
    tick1s = np.where(fallback, tick1m, tick1s)

    return Bars(
        tf=tf,
        t=t,
        ymd=(t.year * 10000 + t.month * 100 + t.day).to_numpy(),
        hhmm=(t.hour * 100 + t.minute).to_numpy(),
        o=ao1[starts],
        h=np.maximum.reduceat(ah1, starts),
        l=np.minimum.reduceat(al1, starts),
        c=ac1[ends - 1],
        v=np.add.reduceat(v1, starts),
        adj=adj1[starts],
        delta={"tick1s": tick1s, "tick1m": tick1m, "clv1m": np.add.reduceat(d_clv1m, starts)},
        delta_fallback=fallback,
        m_lo=starts,
        m_hi=ends,
        m_o=ao1,
        m_h=ah1,
        m_l=al1,
        m_c=ac1,
        m_t=m.index.tz_convert(EXCH_TZ),
        m_adj=adj1,
        rolls=rolls,
    )


def rth_daily(bars: Bars, open_hhmm: int = 830, close_hhmm: int = 1500) -> pd.DataFrame:
    """One row per regular-hours session (CT date): the last bar closing in (08:30, 15:00] CT.

    Half-days (12:00/12:15 CT closes) are included. ``close_adj`` makes returns roll-free; returns are divided
    by the previous *raw* close. ``i`` is the chart-bar index of that close.
    """
    mask = (bars.hhmm > open_hhmm) & (bars.hhmm <= close_hhmm)
    idx = np.flatnonzero(mask)
    d = pd.DataFrame({
        "ymd": bars.ymd[idx],
        "close_adj": bars.c[idx],
        "close_raw": bars.c[idx] - bars.adj[idx],
        "i": idx,
    })
    d = d.drop_duplicates("ymd", keep="last").set_index("ymd")
    d["ret"] = d["close_adj"].diff() / d["close_raw"].shift(1)
    return d
