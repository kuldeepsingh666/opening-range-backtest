"""MultiCharts semantics of the published IVB code, on hand-built bars (ORB = [100, 110])."""

from __future__ import annotations

import pytest

from ivb.strategy import Params, run
from tests.conftest import make_bars, session

D = "2024-03-05"
P = Params(delta="tick1m")


def flat(hh, px):
    return (hh, px, px, px, px)


def test_orb_window_entry_price_stop_and_target():
    rows = session(D, after=[("09:05", 109, 112, 108, 111)] + [flat(f"{h:02d}:{m:02d}", 111) for h, m in
                                                               [(9, 10), (9, 15), (13, 55), (14, 0)]])
    tr = run(make_bars(rows), P).trades
    assert len(tr) == 1
    t = tr.iloc[0]
    assert t.orb_high == 110 and t.orb_low == 100          # the 08:30 bar is not in the range
    assert str(t.t_in)[11:16] == "09:05" and t.px_in == 111  # first bar after 09:00, filled at its close
    assert t.sl == 100 and t.tp == 122                       # TP = EP + 1.0 x (EP - SL)
    assert t.reason == "EOD" and str(t.t_out)[11:16] == "14:00" and t.px_out == 111


def test_bar_after_entry_is_unprotected_then_gap_fill_at_open():
    rows = session(D, after=[
        ("09:05", 109, 112, 108, 111),     # entry at 111, SL 100
        ("09:10", 111, 111, 95, 96),       # through the stop, but no exit order is live on this bar
        ("09:15", 94, 97, 93, 96),         # stop live now; bar opens below it -> filled at the open
        flat("14:00", 96)])
    t = run(make_bars(rows), P).trades.iloc[0]
    assert (str(t.t_out)[11:16], t.reason, t.px_out) == ("09:15", "SL", 94)


def test_target_limit_and_eod():
    rows = session(D, after=[("09:05", 109, 112, 108, 111), flat("09:10", 112),
                             ("09:15", 112, 125, 111, 124)])
    t = run(make_bars(rows), P).trades.iloc[0]
    assert (t.reason, t.exit_kind, t.px_out) == ("TP", "limit", 122)


def test_one_trade_per_day():
    rows = session(D, after=[("09:05", 109, 112, 108, 111), flat("09:10", 111), ("09:15", 111, 111, 99, 100),
                             ("09:20", 100, 115, 100, 114), flat("14:00", 114)])
    tr = run(make_bars(rows), P).trades
    assert len(tr) == 1 and tr.iloc[0].reason == "SL"


def test_failed_delta_does_not_use_up_the_day():
    after = [("09:05", 109, 112, 108, 111), ("09:10", 111, 113, 110, 112), flat("14:00", 112)]
    rows = session(D, after=after)
    delta = [1000.0] * len(rows)
    delta[7] = 150.0                            # the 09:05 breakout bar fails DeltaThreshold 200
    tr = run(make_bars(rows, delta), P).trades
    assert len(tr) == 1 and str(tr.iloc[0].t_in)[11:16] == "09:10" and tr.iloc[0].px_in == 112
    tr_off = run(make_bars(rows, delta), Params(delta="off")).trades
    assert str(tr_off.iloc[0].t_in)[11:16] == "09:05"


def test_entry_on_1400_bar_is_held_to_next_day_1400():
    d2 = "2024-03-06"
    rows = session(D, after=[flat("13:55", 109), ("14:00", 109, 112, 109, 111), flat("14:05", 111),
                             flat("23:55", 111)])
    rows += [flat_row(f"{d2} 00:00", 111)]
    # next day: huge move through the old TP (122) after midnight does NOT exit (levels were reset)
    rows += session(d2, orb=(100, 130), after=[("09:05", 125, 131, 124, 125), flat("14:00", 126)], pre_close=111)
    tr = run(make_bars(rows), P).trades
    assert len(tr) == 1
    t = tr.iloc[0]
    assert str(t.t_in)[:16] == f"{D} 14:00" and str(t.t_out)[:16] == f"{d2} 14:00" and t.reason == "EOD"


def flat_row(ts, px):
    return (ts, px, px, px, px)


def test_early_close_exits_on_first_evening_bar():
    rows = session(D, after=[("09:05", 109, 112, 108, 111), flat("12:00", 112), flat("17:05", 113)])
    t = run(make_bars(rows), P).trades.iloc[0]
    assert str(t.t_out)[11:16] == "17:05" and t.px_out == 113 and t.reason == "EOD"


@pytest.mark.parametrize("open_px,first", [(118, "TP"), (104, "SL")])
def test_same_bar_target_and_stop_uses_open_proximity(open_px, first):
    # SL 100, TP 122; bar spans both. Open nearer the high -> high first (TP); nearer the low -> SL.
    rows = session(D, after=[("09:05", 109, 112, 108, 111), flat("09:10", 111),
                             ("09:15", open_px, 123, 99, 110)])
    t = run(make_bars(rows), P).trades.iloc[0]
    assert t.reason == first


def test_short_mirror():
    rows = session(D, after=[("09:05", 101, 102, 98, 99), flat("09:10", 99), ("09:15", 99, 100, 87, 88)])
    delta = [-1000.0] * len(rows)
    t = run(make_bars(rows, delta), Params(side="short")).trades.iloc[0]
    assert t.side == -1 and t.px_in == 99 and t.sl == 110 and t.tp == 88 and t.reason == "TP"


def test_pdf1_buy_stop_variant_fills_at_range_high():
    rows = session(D, after=[flat("09:05", 108), ("09:10", 108, 113, 107, 112), flat("14:00", 112)])
    t = run(make_bars(rows), Params(entry="stop", delta="off")).trades.iloc[0]
    assert t.entry_kind == "stop" and t.px_in == 110 and t.tp == 120 and str(t.t_in)[11:16] == "09:10"
