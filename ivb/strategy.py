"""The "FabioValentini IVB Model" signal (PDF 2, appendix) ported to Python with MultiCharts semantics.

Published inputs: ORB_Start 8:30, ORB_Dur_Min 30, Trade_End 14:00 (exchange time, Chicago), TP_RR_Ratio 1.0,
Num_Contracts 1, DeltaThreshold 200, UseCumulativeDelta false, CumDeltaThreshold 500; 5-minute NQ bars.

How MultiCharts runs it (no intrabar order generation), and so how this engine runs it, for every bar i:

1. Orders issued at the close of bar i-1 for the "next bar" (the TP limit, the SL stop, or PDF 1's buy stop) are
   filled or expire inside bar i. A stop/limit whose price the bar *opens* beyond fills at the open.
2. The script runs at the close of bar i. ``MarketPosition`` is the position after step 1 and does not change
   inside the calculation, even after an order is issued.
3. "This bar on close" orders (the entry, the EOD exit) fill at bar i's close.

Consequences the published code has, which the engine reproduces rather than "fixes":

* The TP/SL block runs *before* the entry block, so on the entry bar ``MarketPosition = 0`` and no exit orders
  are sent. The bar after the entry is unprotected; TP/SL are live from the second bar on (gap fills possible).
* The EOD exit fires on the first bar with ``Time >= 1400`` after one with ``Time < 1400``. On early-close
  holidays (last bar 12:00/12:15 CT) that is the 17:05 bar of the evening session.
* An entry on the 14:00 bar itself (Trade_Active includes 14:00) is not closed that day; the new-day reset at
  midnight zeroes Pos_SL/Pos_TP, so it is held until the next day's 14:00 bar.
* ``Long_Done_Today`` is set only when the entry order is sent, so a breakout bar that fails the delta test
  does not use up the day: the next bar that closes above the range with enough delta can still enter.

Same-bar TP and SL: MultiCharts assumes the bar went Open -> High -> Low -> Close when the open is nearer the
high, else Open -> Low -> High -> Close. ``intrabar="m1"`` resolves it on the 1-minute bars instead (bar
magnifier), applying the same rule inside each minute.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from .data import TICK, Bars


@dataclass(frozen=True)
class Params:
    # --- inputs of the published signal ---
    orb_start_h: int = 8
    orb_start_m: int = 30
    orb_dur_min: int = 30
    trade_end_h: int = 14
    trade_end_m: int = 0
    tp_rr: float = 1.0
    num_contracts: int = 1
    delta_threshold: float = 200.0
    use_cumulative_delta: bool = False
    cum_delta_threshold: float = 500.0
    # --- study switches (not inputs of the published script) ---
    delta: str = "tick1m"      # delta proxy: tick1m | tick1s | clv1m | off (the video's delta-free base).
                               # tick1m is the default because it reproduces the delta effect the video
                               # measured in MultiCharts on the half we fully cover (+$14.6k vs +$15k).
    entry: str = "close"       # close: published code (Buy this bar on close); stop: PDF 1 excerpt (next bar at ORB_High stop)
    side: str = "long"         # long (published) | short | both (the video's mirrored test)
    intrabar: str = "ohlc"     # ohlc: MultiCharts' path assumption | m1: 1-minute bar magnifier
    limit_through_ticks: int = 0  # 0: a limit fills when touched
    trend: str | None = None   # None | "sma50": only trade when the prior RTH close is above its 50-day SMA

    def label(self) -> str:
        bits = [f"delta={self.delta}", f"entry={self.entry}", f"side={self.side}"]
        if self.intrabar != "ohlc":
            bits.append(f"intrabar={self.intrabar}")
        if self.limit_through_ticks:
            bits.append(f"limit+{self.limit_through_ticks}t")
        if self.trend:
            bits.append(f"trend={self.trend}")
        return ", ".join(bits)


def _hhmm_add(h: int, m: int, add: int) -> int:
    v = (h * 60 + m + add) % (24 * 60)
    return (v // 60) * 100 + v % 60


@dataclass
class Result:
    trades: pd.DataFrame
    params: Params
    bars: Bars


TRADE_COLS = ["side", "i_sig", "i_in", "i_out", "px_in", "px_out", "reason", "entry_kind", "exit_kind",
              "orb_high", "orb_low", "sl", "tp", "risk_pts", "delta_sig", "delta_fallback"]


def _trend_ok(bars: Bars, kind: str | None) -> np.ndarray | None:
    """Per-bar flag: previous RTH close above the SMA of the previous ``n`` RTH closes (known before 08:30)."""
    if kind is None:
        return None
    n = int(kind.replace("sma", ""))
    from .data import rth_daily

    d = rth_daily(bars)
    ok = (d["close_adj"] > d["close_adj"].rolling(n).mean()).shift(1)
    flag = pd.Series(bars.ymd).map(ok.astype(float)).fillna(0.0).to_numpy() > 0.5
    return flag


def run(bars: Bars, p: Params = Params(), start=None, end=None) -> Result:
    """Simulate the signal on ``bars``; signals are only taken for bars in [start, end) (exchange time).

    A trade opened inside the window runs to its exit even past ``end``. Prices in the trade list are raw
    (unadjusted) front-month prices; P&L uses the adjusted series, so it is roll-free.
    """
    o, h, l, c = bars.o, bars.h, bars.l, bars.c
    hhmm, ymd = bars.hhmm, bars.ymd
    n = len(c)
    i0 = 1 if start is None else max(1, bars.index_at(start))
    i1 = n if end is None else bars.index_at(end)
    use_delta = p.delta != "off"
    dl = bars.delta[p.delta] if use_delta else np.zeros(n)
    dfb = bars.delta_fallback if p.delta == "tick1s" else np.zeros(n, bool)
    trend = _trend_ok(bars, p.trend)
    rr, thr, cthr = p.tp_rr, p.delta_threshold, p.cum_delta_threshold
    through = p.limit_through_ticks * TICK
    magnify = p.intrabar == "m1"
    allow_long = p.side in ("long", "both")
    allow_short = p.side in ("short", "both")

    orb_start = p.orb_start_h * 100 + p.orb_start_m
    orb_end = _hhmm_add(p.orb_start_h, p.orb_start_m, p.orb_dur_min)
    trade_end = p.trade_end_h * 100 + p.trade_end_m

    def exit_fill(i: int, side: int, tp: float, sl: float):
        """TP limit and SL stop resting during bar i (or its 1-minute bars). Returns (price, reason, kind)."""
        if magnify:
            segs = range(bars.m_lo[i], bars.m_hi[i])
            O, H, L = bars.m_o, bars.m_h, bars.m_l
        else:
            segs = (i,)
            O, H, L = o, h, l
        for j in segs:
            oj, hj, lj = O[j], H[j], L[j]
            if side > 0:
                if oj >= tp + through:
                    return oj, "TP", "limit"
                if oj <= sl:
                    return oj, "SL", "stop"
                hit_tp, hit_sl = hj >= tp + through, lj <= sl
            else:
                if oj <= tp - through:
                    return oj, "TP", "limit"
                if oj >= sl:
                    return oj, "SL", "stop"
                hit_tp, hit_sl = lj <= tp - through, hj >= sl
            if hit_tp and hit_sl:
                high_first = (hj - oj) < (oj - lj)
                tp_first = high_first if side > 0 else not high_first
                return (tp, "TP", "limit") if tp_first else (sl, "SL", "stop")
            if hit_tp:
                return tp, "TP", "limit"
            if hit_sl:
                return sl, "SL", "stop"
        return None

    trades: list[tuple] = []
    # --- EasyLanguage variables ---
    cur_date = ymd[0]
    prev_bar_time = hhmm[0]
    orb_inited = orb_ended = False
    orb_h = orb_l = 0.0
    long_done = short_done = False
    was_pos = False
    pos_sl = pos_tp = 0.0
    pos_sl_live = pos_tp_live = 0.0        # the levels resting for the current bar
    cum_delta = 0.0
    # --- broker state ---
    mp = 0                 # +1 long, -1 short
    pos = None             # open trade record (list)
    pend_exit = False      # TP/SL resting for the current bar
    pend_stop = None       # (price, sl, tp) buy stop resting for the current bar (entry="stop")

    for i in range(1, n):
        # 1) next-bar orders from the close of bar i-1
        if mp != 0 and pend_exit:
            f = exit_fill(i, mp, pos_tp_live, pos_sl_live)
            if f is not None:
                pos[3], pos[5], pos[6], pos[8] = i, f[0], f[1], f[2]
                trades.append(tuple(pos))
                mp, pos = 0, None
        elif mp == 0 and pend_stop is not None:
            stop_px, s_sl, s_tp = pend_stop
            fill = o[i] if o[i] >= stop_px else (stop_px if h[i] >= stop_px else None)
            if fill is not None:
                mp = 1
                pos_sl, pos_tp = s_sl, s_tp
                long_done = True
                pos = [1, i - 1, i, -1, fill, np.nan, "", "stop", "", orb_h, orb_l, s_sl, s_tp,
                       stop_px - s_sl, dl[i - 1], bool(dfb[i - 1])]
        pend_exit = False
        pend_stop = None
        mp_calc = mp

        # 2) the script at the close of bar i
        if ymd[i] != cur_date:                                   # NEW DAY RESET
            cur_date = ymd[i]
            orb_inited = orb_ended = False
            orb_h = orb_l = 0.0
            long_done = short_done = False
            was_pos = False
            pos_sl = pos_tp = 0.0
            cum_delta = 0.0
        bt = hhmm[i]
        in_orb = orb_start < bt <= orb_end
        active = orb_end < bt <= trade_end
        bar_delta = dl[i]
        if orb_start < bt <= trade_end:
            cum_delta += bar_delta
        if in_orb:                                               # BUILD ORB
            if not orb_inited:
                orb_h, orb_l, orb_inited = h[i], l[i], True
            else:
                if h[i] > orb_h:
                    orb_h = h[i]
                if l[i] < orb_l:
                    orb_l = l[i]
        if not orb_ended and orb_inited and bt > orb_end:
            orb_ended = True
        if mp_calc != 0:                                         # DETECT POSITION -> FLAT
            was_pos = True
        if mp_calc == 0 and was_pos:
            was_pos = False
            pos_sl = pos_tp = 0.0
        eod = False
        if bt >= trade_end and prev_bar_time < trade_end and mp_calc != 0:   # EOD EXIT
            eod = True
        prev_bar_time = bt
        if mp_calc != 0 and pos_sl != 0 and pos_tp != 0 and not eod:        # TP / SL WHILE IN POSITION
            pend_exit = True
            pos_tp_live, pos_sl_live = pos_tp, pos_sl
        if eod:
            pos[3], pos[5], pos[6], pos[8] = i, c[i], "EOD", "market"
            trades.append(tuple(pos))
            mp, pos = 0, None

        # ENTRY LOGIC (MarketPosition as of the start of this calculation)
        if not (orb_ended and active and mp_calc == 0 and i0 <= i < i1):
            continue
        if trend is not None and not trend[i]:
            continue
        if p.entry == "stop":
            if allow_long and not long_done:
                ep, sl = orb_h, orb_l
                pend_stop = (ep, sl, ep + rr * (ep - sl))
            continue
        ci = c[i]
        if allow_long and not long_done and ci > orb_h:
            ep, sl = ci, orb_l
            if sl < ep:
                ok = (bar_delta >= thr) if use_delta else True
                if use_delta and p.use_cumulative_delta:
                    ok = ok and cum_delta >= cthr
                if ok:
                    tp = ep + rr * (ep - sl)
                    pos_sl, pos_tp = sl, tp
                    mp = 1
                    long_done = True
                    pos = [1, i, i, -1, ep, np.nan, "", "market", "", orb_h, orb_l, sl, tp, ep - sl,
                           bar_delta, bool(dfb[i])]
        elif allow_short and not short_done and ci < orb_l:
            ep, sl = ci, orb_h
            if sl > ep:
                ok = (bar_delta <= -thr) if use_delta else True
                if use_delta and p.use_cumulative_delta:
                    ok = ok and cum_delta <= -cthr
                if ok:
                    tp = ep - rr * (sl - ep)
                    pos_sl, pos_tp = sl, tp
                    mp = -1
                    short_done = True
                    pos = [-1, i, i, -1, ep, np.nan, "", "market", "", orb_h, orb_l, sl, tp, sl - ep,
                           bar_delta, bool(dfb[i])]

    tr = pd.DataFrame(trades, columns=TRADE_COLS)
    if len(tr):
        tr["i_in"] = tr["i_in"].astype(int)
        tr["i_out"] = tr["i_out"].astype(int)
        tr["pts"] = tr["side"] * (tr["px_out"] - tr["px_in"])            # adjusted prices: roll-free
        adj_in, adj_out = bars.adj[tr["i_in"].to_numpy()], bars.adj[tr["i_out"].to_numpy()]
        for k in ("px_in", "sl", "tp", "orb_high", "orb_low"):
            tr[k] = tr[k] - adj_in
        tr["px_out"] = tr["px_out"] - adj_out
        tr["t_sig"] = bars.t[tr["i_sig"].to_numpy()]
        tr["t_in"] = bars.t[tr["i_in"].to_numpy()]
        tr["t_out"] = bars.t[tr["i_out"].to_numpy()]
        tr["day"] = pd.to_datetime(bars.ymd[tr["i_sig"].to_numpy()].astype(str))
        tr["bars"] = tr["i_out"] - tr["i_in"]
        tr["n_slip"] = (tr["entry_kind"] != "limit").astype(int) + (tr["exit_kind"] != "limit").astype(int)
        tr["contracts"] = float(p.num_contracts)
    return Result(tr, p, bars)


def params_dict(p: Params) -> dict:
    return asdict(p)
