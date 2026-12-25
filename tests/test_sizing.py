"""The sizing estimators must only use information from before the trading session."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ivb import sizing as S


def test_ewma_uses_values_up_to_t():
    x = pd.Series([1.0, 1.0, 1.0, 9.0, 1.0])
    v = S.ewma_var(x, halflife=2, seed_n=2)
    assert v.iloc[2] == 1.0 and v.iloc[3] > 1.0


class _Stub(S.Sizer):
    """A Sizer on a hand-made daily series (no bars needed)."""

    def __init__(self, ret: pd.Series, px: pd.Series):
        self.ret, self.px, self.days = ret, px, ret.index
        self.pnl1 = None


def _series(n=90, seed=0):
    days = pd.bdate_range("2024-01-01", periods=n)
    r = pd.Series(np.random.default_rng(seed).normal(0, 0.01, n), index=days)
    return r, pd.Series(np.linspace(15000, 16000, n), index=days)


def test_daily_vol_is_known_before_the_session():
    r, px = _series()
    base = _Stub(r, px).daily_vol_dollar(20)
    k = 50
    r2 = r.copy()
    r2.iloc[k] = 0.2                      # a shock on session k
    shocked = _Stub(r2, px).daily_vol_dollar(20)
    assert np.isclose(base.iloc[k], shocked.iloc[k])        # session k's weight ignores session k
    assert not np.isclose(base.iloc[k + 1], shocked.iloc[k + 1])


def test_monthly_rv_uses_the_previous_month_only():
    r, px = _series()
    base = _Stub(r, px).monthly_rv2()
    r2 = r.copy()
    feb = r.index[(r.index.month == 2)]
    r2.loc[feb[5]] = 0.2
    shocked = _Stub(r2, px).monthly_rv2()
    assert np.allclose(base[base.index.month <= 2], shocked[shocked.index.month <= 2], equal_nan=True)
    assert not np.allclose(base[base.index.month == 3], shocked[shocked.index.month == 3])


def test_normalise_and_cap():
    w = S.normalise(np.array([1.0, 2.0, 3.0]))
    assert np.isclose(w.mean(), 1.0)
    assert S.capped(w, 1.2).max() == 1.2
