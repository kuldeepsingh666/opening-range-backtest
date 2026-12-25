"""Synthetic 5-minute bars on the MultiCharts clock, for engine tests."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ivb.data import EXCH_TZ, Bars


def make_bars(rows: list[tuple], delta: list[float] | None = None) -> Bars:
    """rows: (close time 'YYYY-MM-DD HH:MM' in CT, open, high, low, close). One 1-minute bar per chart bar."""
    t = pd.DatetimeIndex([pd.Timestamp(r[0], tz=EXCH_TZ) for r in rows])
    o, h, l, c = (np.array([r[k] for r in rows], float) for k in (1, 2, 3, 4))
    n = len(rows)
    d = np.array(delta if delta is not None else [1000.0] * n, float)
    idx = np.arange(n)
    return Bars(
        tf=5, t=t, ymd=(t.year * 10000 + t.month * 100 + t.day).to_numpy(),
        hhmm=(t.hour * 100 + t.minute).to_numpy(), o=o, h=h, l=l, c=c, v=np.full(n, 5000.0),
        adj=np.zeros(n), delta={"tick1m": d, "tick1s": d, "clv1m": d}, delta_fallback=np.zeros(n, bool),
        m_lo=idx, m_hi=idx + 1, m_o=o, m_h=h, m_l=l, m_c=c, m_t=t - pd.Timedelta(minutes=5), m_adj=np.zeros(n),
    )


def session(day: str, orb=(100.0, 110.0), after: list[tuple] | None = None, pre_close: float = 105.0):
    """A session: one pre-ORB bar at 08:30, six ORB bars 08:35-09:00 spanning [low, high], then ``after``.

    ``after`` holds (HH:MM, open, high, low, close) tuples for bars from 09:05 on.
    """
    lo, hi = orb
    rows = [(f"{day} 08:30", pre_close, pre_close, pre_close, pre_close)]
    for k, hh in enumerate(["08:35", "08:40", "08:45", "08:50", "08:55", "09:00"]):
        if k == 1:
            rows.append((f"{day} {hh}", 105, hi, 104, 105))
        elif k == 3:
            rows.append((f"{day} {hh}", 105, 106, lo, 105))
        else:
            rows.append((f"{day} {hh}", 105, 106, 104, 105))
    for a in after or []:
        rows.append((f"{day} {a[0]}",) + tuple(a[1:]))
    return rows


@pytest.fixture
def mk():
    return make_bars
