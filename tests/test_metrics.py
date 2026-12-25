from __future__ import annotations

import numpy as np
import pandas as pd

from ivb import metrics as M
from ivb.robustness import binom_ci


def test_adjusted_profit_matches_pdf_arithmetic():
    nw, aw, nl, al = 480, 1474.41, 343, -1580.17
    assert abs((nw - np.sqrt(nw)) * aw - 675_412.38) < 2
    assert abs((nl + np.sqrt(nl)) * al - -571_265.25) < 2


def test_binomial_ci_matches_pdf():
    lo, hi = binom_ci(480, 823)
    assert round(lo, 3) == 0.550 and round(hi, 3) == 0.617


def _trades(rows):
    return pd.DataFrame(rows, columns=["pts", "n_slip", "contracts"])


def test_multicharts_native_costs_reproduce_pdf_extremes():
    # largest winner: TP limit exit -> only the entry is slipped; largest loser: EOD market exit -> both fills
    tr = _trades([(9825 / 20, 1, 1.0), (-8525 / 20, 2, 1.0)])
    net = M.pnl_table(tr, M.MC_NATIVE)["net"].round(2).tolist()
    assert net == [9811.0, -8544.0]


def test_drawdown_with_capital():
    dd, pct = M._drawdown(np.cumsum([100, -50, -100, 300]), 1000.0)
    assert dd == 150 and abs(pct - 150 / 1100) < 1e-12


def test_months_between():
    assert M.months_between("2021-01-01", "2026-04-16") == 64
