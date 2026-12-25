"""Fetch the NQ data NQ5 lacks, so the PDFs' full backtest window (2021-01-01 → 2026-04-16) can be re-run.

    DATABENTO_API_KEY=db-... python3 fetch_gap.py minutes    # NQ.n.0 ohlcv-1m 2020-10-01 → 2021-09-12 22:00 UTC
    DATABENTO_API_KEY=db-... python3 fetch_gap.py seconds    # ohlcv-1s for the breakout-candidate bars only

``minutes`` writes, next to the existing NQ5 files (which it never touches):
    data/market/NQ_1m_2020-10-01_2021-09-12.csv          same schema as NQ_1m.csv (time,open,high,low,close,volume)
    data/market/NQ_ohlcv-1m_2020-10-01_2021-09-12.dbn.zst the raw Databento file (with instrument ids)
The three months before 2021 are warm-up for the volatility estimators.

``seconds`` fetches 1-second bars only for the 5-minute bars that could trigger an entry (a close above the
opening-range high between 09:05 and 14:00 CT, the first 10 per session), 2021-01-01 → 2021-09-12. It stores the
per-minute 1-second tick-rule delta in data/NQ_delta1s_1m_gap.parquet, computed the same way as the existing
cache: the tick rule with carry, reset at the start of each window. Each window is saved as it arrives
(data/raw/1s_windows/), so an interrupted run resumes without paying twice.

``minutes`` is priced with Databento's free metadata endpoint first; ``seconds`` is estimated from a measured
$0.0834 per 390-minute regular-hours session. Both abort above ``--budget``.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from ivb.data import NQ5_DIR as NQ5

ROOT = Path(__file__).resolve().parent
DATASET = "GLBX.MDP3"
SYMBOL = "NQ.n.0"
M_START, M_END = "2020-10-01", "2021-09-12T22:00:00"      # NQ5 begins 2021-09-12 22:00 UTC
S_START, S_END = "2021-01-01", "2021-09-12"
CSV = NQ5 / "NQ_1m_2020-10-01_2021-09-12.csv"
DBN = NQ5 / "NQ_ohlcv-1m_2020-10-01_2021-09-12.dbn.zst"
DELTA_GAP = ROOT / "data" / "NQ_delta1s_1m_gap.parquet"
WIN_DIR = ROOT / "data" / "raw" / "1s_windows"          # one parquet per candidate window (resume state)


def client():
    import databento as db

    key = os.environ.get("DATABENTO_API_KEY")
    if not key:
        sys.exit("DATABENTO_API_KEY is not set")
    return db.Historical(key)


def minutes(budget: float) -> None:
    c = client()
    cost = c.metadata.get_cost(dataset=DATASET, symbols=[SYMBOL], schema="ohlcv-1m", start=M_START, end=M_END,
                               stype_in="continuous")
    print(f"ohlcv-1m {M_START} → {M_END}: ${cost:.4f}")
    if cost > budget:
        sys.exit(f"above budget ${budget}")
    if CSV.exists():
        sys.exit(f"{CSV} exists; delete it to re-download")
    data = c.timeseries.get_range(dataset=DATASET, symbols=[SYMBOL], schema="ohlcv-1m", start=M_START, end=M_END,
                                  stype_in="continuous")
    NQ5.mkdir(parents=True, exist_ok=True)
    data.to_file(str(DBN))
    df = data.to_df()
    out = df[["open", "high", "low", "close", "volume"]].copy()
    out.index.name = "time"
    out.to_csv(CSV)
    print(f"{len(out):,} bars {out.index[0]} → {out.index[-1]} → {CSV.name}; instrument ids: "
          f"{df['instrument_id'].unique().tolist()}")


def candidate_windows() -> pd.DataFrame:
    """5-minute bars closing 09:05-14:00 CT above the 08:30-09:00 CT range high: the first 10 per session."""
    from ivb.data import EXCH_TZ, load_bars

    b = load_bars(5)
    t = b.t
    rows = []
    lo_i, hi_i = b.index_at(pd.Timestamp(S_START, tz=EXCH_TZ)), b.index_at(pd.Timestamp(S_END, tz=EXCH_TZ))
    cur, orb_h, n = None, None, 0
    for i in range(lo_i, hi_i):
        if b.ymd[i] != cur:
            cur, orb_h, n = b.ymd[i], -np.inf, 0
        hh = b.hhmm[i]
        if 830 < hh <= 900:
            orb_h = max(orb_h, b.h[i])
        elif 900 < hh <= 1400 and b.c[i] > orb_h and n < 10 and np.isfinite(orb_h):
            close_utc = t[i].tz_convert("UTC")
            rows.append({"ymd": cur, "start": close_utc - pd.Timedelta(minutes=6), "end": close_utc})
            n += 1
    w = pd.DataFrame(rows).sort_values("start")
    # merge overlapping or touching windows (a 1-minute lead-in sets the tick sign carry)
    merged = []
    for r in w.itertuples():
        if merged and r.start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], r.end)
        else:
            merged.append([r.start, r.end])
    return pd.DataFrame(merged, columns=["start", "end"])


def seconds(budget: float) -> None:
    """Resumable: each window is saved to data/raw/1s_windows/ as it arrives and skipped on a re-run."""
    import time
    from concurrent.futures import ThreadPoolExecutor


    w = candidate_windows()
    WIN_DIR.mkdir(parents=True, exist_ok=True)
    for f in WIN_DIR.glob("*.parquet"):                          # a file cut off by an interrupted run is refetched
        try:
            pd.read_parquet(f)
        except Exception:
            f.unlink()
    todo = [r for r in w.itertuples() if not _win_path(r.start).exists()]
    todo_min = sum((r.end - r.start).total_seconds() / 60 for r in todo)
    est = 0.0834 / 390 * todo_min                           # measured: $0.0834 per 390-minute RTH session
    print(f"{len(w)} windows, {len(todo)} still to fetch ({todo_min:,.0f} minutes), estimated ${est:.2f}", flush=True)
    if est > budget:
        sys.exit(f"above budget ${budget}")
    def fetch(r) -> bool:
        c = client()                                             # one client per worker thread
        for attempt in range(5):
            try:
                d = c.timeseries.get_range(dataset=DATASET, symbols=[SYMBOL], schema="ohlcv-1s", start=r.start,
                                           end=r.end, stype_in="continuous").to_df()
                break
            except Exception as e:                               # network resets: back off and retry
                print(f"  window {r.start}: {type(e).__name__}, retry {attempt + 1}", flush=True)
                time.sleep(5 * (attempt + 1))
        else:
            return False
        cols = ["open", "high", "low", "close", "volume", "instrument_id"]
        tmp = _win_path(r.start).with_suffix(".tmp")
        (d[cols] if len(d) else pd.DataFrame(columns=cols)).to_parquet(tmp)
        tmp.rename(_win_path(r.start))                           # atomic: a window is either complete or absent
        return True

    with ThreadPoolExecutor(max_workers=4) as ex:
        ok = list(ex.map(fetch, todo))
    print(f"fetched {sum(ok)}/{len(todo)}", flush=True)
    if not all(ok):
        sys.exit("some windows failed; re-run to resume")
    build_delta(w)


def _win_path(start: pd.Timestamp) -> Path:
    return WIN_DIR / f"{start.strftime('%Y%m%dT%H%M')}.parquet"


def build_delta(w: pd.DataFrame) -> None:
    """Per-minute 1-second tick-rule delta from the saved windows (carry reset at each window, lead-in dropped)."""
    from ivb.data import tick_sign

    parts = []
    for r in w.itertuples():
        d = pd.read_parquet(_win_path(r.start))
        if d.empty:
            continue
        d = d[~d.index.duplicated(keep="last")].sort_index()
        cl, v = d["close"].to_numpy(float), d["volume"].to_numpy(float)
        same = np.r_[False, d["instrument_id"].to_numpy()[1:] == d["instrument_id"].to_numpy()[:-1]]
        delta = v * tick_sign(cl) * np.where(same | (np.arange(len(cl)) == 0), 1.0, 0.0)
        g = pd.DataFrame({"delta_1s": delta, "vol_1s": v}, index=d.index.floor("1min")).groupby(level=0).sum()
        parts.append(g[g.index >= r.start + pd.Timedelta(minutes=1)])      # drop the lead-in minute
    out = pd.concat(parts).sort_index()
    out = out[~out.index.duplicated(keep="first")]
    out.index.name = "time"
    out.to_parquet(DELTA_GAP)
    print(f"{len(out):,} minutes of 1-second delta → {DELTA_GAP.name}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["minutes", "seconds"])
    ap.add_argument("--budget", type=float, default=3.0)
    a = ap.parse_args()
    (minutes if a.what == "minutes" else seconds)(a.budget)
