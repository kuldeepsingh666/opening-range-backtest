"""Position-sizing schemes from the volatility papers and Conti's video.

Every scheme returns a raw weight per trade (NQ contracts up to a constant), known before the order is sent:

``fixed``        1 contract (the published model).
``risk``         1 / (entry - stop): constant dollar risk per trade, Conti's "volatility target sizing" in the
                 companion video ("we size the contracts in a way that every single trade risks the same dollar
                 amount"). The stop distance is known at the signal bar's close.
``ewma{h}``      Harvey et al. (2018) §1.2: 1 / (sigma_hat x P), sigma_hat = EWMA of squared daily returns (zero
                 mean), half-life h sessions, through the previous session; P = previous raw close, so the
                 contract count targets a constant dollar volatility.
``rv5m{h}``      Harvey et al. §2.5: daily realized variance from 5-minute returns inside 09:15-14:00 Chicago (the
                 paper's window), EWMA with half-life h, square-rooted.
``mm_var``       Moreira & Muir (2017) eq. (1)-(2): c / RV^2 of the previous *calendar month's* daily returns
                 (demeaned), held for the whole month, divided by P.
``mm_vol``       Moreira & Muir Table IV/V: c / RV (inverse volatility instead of variance).
``mm_var22``     c / RV^2 over a rolling 22 sessions through the previous session (daily-updated variant).
``mm_exp``       Moreira & Muir Table IV/V "expected variance": AR(1) forecast of log monthly RV^2, fitted on an
                 expanding window (no look-ahead).
``mm_cap1/1.5``  Moreira & Muir Table IV/V leverage limits: ``mm_var`` normalised, then capped at 1 and 1.5.
``strat{h}``     Harvey et al. §5 "portfolio level": 1 / EWMA volatility of the strategy's own daily P&L per
                 contract (zero on days without a trade), through the previous session.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Bars, rth_daily


def ewma_var(x: pd.Series, halflife: float, seed_n: int = 20) -> pd.Series:
    """EWMA of x (already squared), seeded with the mean of the first ``seed_n`` values; value at t uses x<=t."""
    a = 1.0 - 0.5 ** (1.0 / halflife)
    v = x.to_numpy(float)
    out = np.full(len(v), np.nan)
    seed = np.nanmean(v[:seed_n])
    s = seed
    for i, xi in enumerate(v):
        if np.isfinite(xi):
            s = (1 - a) * s + a * xi
        out[i] = s
    return pd.Series(out, index=x.index)


def intraday_rv(bars: Bars, a: int = 915, b: int = 1400) -> pd.Series:
    """Sum of squared 5-minute log returns for bars closing in (a, b] CT, per session (Harvey et al. window)."""
    m = (bars.hhmm > a) & (bars.hhmm <= b)
    lc = np.log(bars.c)
    r = np.r_[np.nan, np.diff(lc)]
    d = pd.DataFrame({"ymd": bars.ymd[m], "r2": r[m] ** 2})
    return d.groupby("ymd")["r2"].sum()


class Sizer:
    """Per-trade raw weights for a trade list (``day`` = signal session, ``risk_pts`` = entry - stop)."""

    def __init__(self, bars: Bars, trades: pd.DataFrame, daily_pnl_per_contract: pd.Series | None = None):
        self.bars = bars
        self.tr = trades
        self.d = rth_daily(bars)                       # index: ymd (int) of each regular-hours session
        self.d.index = pd.to_datetime(self.d.index.astype(str))
        self.days = self.d.index
        self.ret = self.d["ret"]
        self.px = self.d["close_raw"]
        self.pnl1 = daily_pnl_per_contract
        rv = intraday_rv(bars)
        rv.index = pd.to_datetime(rv.index.astype(str))
        self.rv5 = rv.reindex(self.days)

    def _prev(self, s: pd.Series) -> pd.Series:
        """Value known before the session: the estimate through the previous session."""
        return s.shift(1)

    def _at_trades(self, s: pd.Series) -> np.ndarray:
        return s.reindex(self.tr["day"]).to_numpy(float)

    def daily_vol_dollar(self, halflife: float) -> pd.Series:
        var = ewma_var(self.ret.fillna(0.0) ** 2, halflife)
        return self._prev(np.sqrt(var) * self.px)

    def rv5_vol_dollar(self, halflife: float) -> pd.Series:
        var = ewma_var(self.rv5.fillna(self.rv5.median()), halflife)
        return self._prev(np.sqrt(var) * self.px)

    def monthly_rv2(self) -> pd.Series:
        """RV^2 of each calendar month's daily returns (demeaned, eq. 2), mapped to the *next* month's sessions."""
        r = self.ret.dropna()
        g = r.groupby(r.index.to_period("M"))
        rv2 = g.apply(lambda x: ((x - x.mean()) ** 2).sum())
        nxt = rv2.copy()
        nxt.index = nxt.index + 1
        return pd.Series(self.days.to_period("M").map(nxt).to_numpy(float), index=self.days)

    def monthly_exp_rv2(self, min_months: int = 3) -> pd.Series:
        """AR(1) forecast of log monthly RV^2 fitted on months up to m-1 only (expanding window)."""
        r = self.ret.dropna()
        g = r.groupby(r.index.to_period("M"))
        lrv = np.log(g.apply(lambda x: ((x - x.mean()) ** 2).sum()))
        fc = {}
        months = list(lrv.index)
        for k in range(1, len(months) + 1):
            m_next = months[k - 1] + 1
            hist = lrv.iloc[:k]
            if len(hist) >= min_months + 1:
                y, x = hist.iloc[1:].to_numpy(), hist.iloc[:-1].to_numpy()
                b, a = np.polyfit(x, y, 1)
                res = y - (a + b * x)
                fc[m_next] = np.exp(a + b * hist.iloc[-1] + 0.5 * res.var())
            else:
                fc[m_next] = np.exp(hist.iloc[-1])
        return pd.Series(self.days.to_period("M").map(pd.Series(fc)).to_numpy(float), index=self.days)

    def rolling_rv2(self, n: int = 22) -> pd.Series:
        r = self.ret
        return self._prev(r.rolling(n).apply(lambda x: ((x - x.mean()) ** 2).sum(), raw=True))

    def strat_vol(self, halflife: float) -> pd.Series:
        if self.pnl1 is None:
            raise ValueError("strategy-level scaling needs daily P&L per contract")
        p = self.pnl1.reindex(self.days, fill_value=0.0)
        var = ewma_var(p ** 2, halflife, seed_n=60)
        return self._prev(np.sqrt(var))

    def weights(self, scheme: str) -> np.ndarray:
        px_at = self._at_trades(self._prev(self.px))
        if scheme == "fixed":
            return np.ones(len(self.tr))
        if scheme == "risk":
            return 1.0 / self.tr["risk_pts"].to_numpy(float)
        if scheme.startswith("ewma"):
            return 1.0 / self._at_trades(self.daily_vol_dollar(float(scheme[4:])))
        if scheme.startswith("rv5m"):
            return 1.0 / self._at_trades(self.rv5_vol_dollar(float(scheme[4:])))
        if scheme == "mm_var":
            return 1.0 / (self._at_trades(self.monthly_rv2()) * px_at)
        if scheme == "mm_vol":
            return 1.0 / (np.sqrt(self._at_trades(self.monthly_rv2())) * px_at)
        if scheme == "mm_var22":
            return 1.0 / (self._at_trades(self.rolling_rv2(22)) * px_at)
        if scheme == "mm_exp":
            return 1.0 / (self._at_trades(self.monthly_exp_rv2()) * px_at)
        if scheme.startswith("strat"):
            return 1.0 / self._at_trades(self.strat_vol(float(scheme[5:])))
        raise ValueError(scheme)


def normalise(w: np.ndarray, ref: np.ndarray | None = None) -> np.ndarray:
    """Scale so the mean weight over ``ref`` (boolean mask; default all) is one contract."""
    ref = np.ones(len(w), bool) if ref is None else ref
    return w / np.nanmean(w[ref])


def capped(w_norm: np.ndarray, cap: float) -> np.ndarray:
    return np.minimum(w_norm, cap)
