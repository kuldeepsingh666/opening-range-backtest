"""Regression checks on the real NQ5 data: the facts that match the PDFs and the video exactly."""

from __future__ import annotations

import pytest

from ivb import metrics as M
from ivb.data import NQ5_DIR, tick_sign
from ivb.strategy import Params, run

pytestmark = pytest.mark.skipif(not (NQ5_DIR / "NQ_1m.csv").exists(), reason="NQ5 data not available")


@pytest.fixture(scope="module")
def bars():
    from ivb.data import load_bars

    return load_bars(5)


def test_clock_bar_close_in_chicago(bars):
    i = bars.index_at("2024-03-05 08:35")            # CST: 14:30-14:35 UTC bar
    assert str(bars.t[i])[:16] == "2024-03-05 08:35" and bars.hhmm[i] == 835


def test_tick_sign_carries():
    assert tick_sign([1, 2, 2, 1, 1, 3]).tolist() == [0, 1, 1, -1, -1, 1]


@pytest.mark.parametrize("delta", ["tick1m", "tick1s", "clv1m", "off"])
def test_pdf_extremes(bars, delta):
    pt = M.pnl_table(run(bars, Params(delta=delta), "2021-09-13", "2026-04-16").trades)
    s = M.summary(bars, pt, "2021-09-13", "2026-04-16")
    assert s["Largest Winning Trade"] == 9825.0 and s["Largest Losing Trade"] == -8525.0
    c = M.summary(bars, M.pnl_table(pt, M.MC_NATIVE), "2021-09-13", "2026-04-16")
    assert c["Largest Winning Trade"] == 9811.0 and c["Largest Losing Trade"] == -8544.0


def test_pdf_runs_with_1s_delta(bars):
    pt = M.pnl_table(run(bars, Params(delta="tick1s"), "2021-09-13", "2026-04-16").trades)
    s = M.summary(bars, pt, "2021-09-13", "2026-04-16")
    assert (s["Max Consecutive Winners"], s["Max Consecutive Losers"]) == (12, 5)


def test_video_second_half_drawdown(bars):
    pt = M.pnl_table(run(bars, Params(delta="off"), "2023-05-25", "2026-05-23").trades)
    dd, _ = M.strategy_drawdown(bars, pt, 100_000.0)
    assert abs(dd - 26_500) < 100                     # video: max strategy drawdown $26,500
