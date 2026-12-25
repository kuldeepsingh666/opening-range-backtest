"""The whole pipeline on made-up prices, so it is tested where the licensed data isn't."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ivb import metrics as M
from ivb import robustness as R
from ivb import sizing as S
from ivb.data import build_bars
from ivb.strategy import Params, run
from ivb.synthetic import bars as synthetic_bars
from ivb.synthetic import minute_bars


@pytest.fixture(scope="module")
def bars():
    return synthetic_bars(sessions=120)


def test_minute_bars_are_valid_prices():
    m = minute_bars(sessions=5)
    assert (m["high"] >= m[["open", "close"]].max(axis=1)).all() and (m["low"] <= m[["open", "close"]].min(axis=1)).all()
    assert m.index.is_monotonic_increasing and m.index.is_unique
    assert (m["close"] * 4 % 1 == 0).all()
    pd.testing.assert_frame_equal(m, minute_bars(sessions=5))


def test_bars_carry_their_chicago_close_time_across_the_clock_change(bars):
    for day in ("2024-03-08", "2024-03-11"):              # US clocks changed on March 10
        i = bars.index_at(f"{day} 08:35")
        assert bars.hhmm[i] == 835 and str(bars.t[i])[:16] == f"{day} 08:35"


@pytest.mark.parametrize("unit", ["s", "us", "ns"])
def test_bars_do_not_depend_on_the_time_unit(unit):
    m = minute_bars(sessions=3)
    got = build_bars(m.set_axis(m.index.as_unit(unit)), sw=[])
    want = build_bars(m, sw=[])
    assert np.array_equal(got.c, want.c) and np.array_equal(got.hhmm, want.hhmm)


def test_a_contract_switch_leaves_no_jump():
    m = minute_bars(sessions=4)
    switch = pd.Timestamp("2024-01-04", tz="UTC")
    rolled = m.copy()
    rolled.loc[rolled.index >= switch, ["open", "high", "low", "close"]] += 200.0
    assert np.allclose(np.diff(build_bars(rolled, sw=[switch]).c), np.diff(build_bars(m, sw=[]).c))


def test_missing_one_second_data_is_flagged(bars):
    assert bars.delta_fallback.all() and np.array_equal(bars.delta["tick1s"], bars.delta["tick1m"])


def test_every_trade_follows_the_published_rules(bars):
    tr = run(bars, Params()).trades
    assert len(tr) > 40 and tr["day"].is_unique
    assert (tr["px_in"] > tr["orb_high"]).all() and np.allclose(tr["sl"], tr["orb_low"])
    assert np.allclose(tr["tp"] - tr["px_in"], tr["px_in"] - tr["sl"])
    entry = tr["t_in"].dt.hour * 100 + tr["t_in"].dt.minute
    assert entry.between(905, 1400).all() and (tr["delta_sig"] >= 200).all()


def test_no_edge_is_found_where_there_is_none(bars):
    net = M.pnl_table(run(bars, Params()).trades)["net"].to_numpy()
    low, high = R.bootstrap_ev(net, n_boot=2000)["ci"]
    assert low < 0 < high


def test_statistics_agree_with_each_other(bars):
    pt = M.pnl_table(run(bars, Params()).trades, M.MC_NATIVE)
    s = M.summary(bars, pt, "2024-01-02", "2024-06-18")
    assert np.isclose(s["Net Profit"], pt["net"].sum())
    assert s["Max Strategy Drawdown"] <= s["Max Close To Close Drawdown"] <= 0      # open trades can only add to it
    shuffled = R.shuffle(pt["net"].to_numpy(), n_perm=50)
    assert np.allclose(shuffled["paths"][:, -1], pt["net"].sum())


@pytest.mark.parametrize("scheme", ["risk", "ewma20", "rv5m15"])
def test_sizing_schemes_give_a_size_for_every_trade(bars, scheme):
    tr = run(bars, Params()).trades.iloc[5:]
    w = S.normalise(S.Sizer(bars, tr).weights(scheme))
    assert (w > 0).all() and np.isclose(w.mean(), 1.0)
