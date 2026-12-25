"""The papers' own yardsticks, applied to daily strategy P&L.

* Harvey et al. (2018) Table 2: Sharpe ratio, vol of vol, mean shortfall (1 %, 5 %), mean exceedance (95 %,
  99 %), all on 21-session overlapping P&L, after scaling each series to 10 % full-sample annual volatility
  ("to facilitate comparison, both the unscaled and volatility-scaled returns are shown at 10 %").
* Moreira & Muir (2017) eq. (3): regress the managed series on the unmanaged one, f_sigma = a + b f + e; the
  intercept is the alpha, a / sd(e) the appraisal ratio. Standard errors are Newey-West.
* A paired circular block bootstrap of the Sharpe-ratio difference (20-session blocks) for significance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ANN = 252


def sharpe(x: np.ndarray) -> float:
    x = np.asarray(x, float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * np.sqrt(ANN)) if sd > 0 else np.nan


def to_10pct(x: pd.Series) -> pd.Series:
    """Rescale daily P&L to returns with 10 % annualised full-sample volatility (Harvey et al.'s k)."""
    return x / (x.std(ddof=1) * np.sqrt(ANN)) * 0.10


def harvey_stats(x: pd.Series) -> dict:
    r = to_10pct(x)
    s21 = r.rolling(21).sum().dropna()
    roll = s21.rolling(ANN).std(ddof=1).dropna() * np.sqrt(ANN / 21)
    q = np.percentile(s21, [1, 5, 95, 99])
    return {
        "Sharpe": sharpe(x.to_numpy()),
        "Sharpe (21d)": float(s21.mean() / s21.std(ddof=1) * np.sqrt(ANN / 21)),
        "vol of vol": float(roll.std(ddof=1)),
        "left 1%": float(s21[s21 <= q[0]].mean()),
        "left 5%": float(s21[s21 <= q[1]].mean()),
        "right 95%": float(s21[s21 >= q[2]].mean()),
        "right 99%": float(s21[s21 >= q[3]].mean()),
        "skew (21d)": float(s21.skew()),
        "kurt (21d)": float(s21.kurt()),
    }


def newey_west_ols(y: np.ndarray, x: np.ndarray, lags: int = 10) -> dict:
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ beta
    n = len(y)
    xtx_inv = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        wgt = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += wgt * (G + G.T)
    V = xtx_inv @ S @ xtx_inv
    se = np.sqrt(np.diag(V))
    return {"alpha": beta[0], "beta": beta[1], "t_alpha": beta[0] / se[0], "resid_sd": e.std(ddof=2),
            "r2": 1 - e.var() / y.var(), "n": n}


def mm_alpha(y: pd.Series, x: pd.Series, lags: int = 10) -> dict:
    """Moreira-Muir alpha of managed ``y`` on unmanaged ``x``; y rescaled to x's volatility (their c)."""
    yy = y * (x.std(ddof=1) / y.std(ddof=1))
    r = newey_west_ols(yy.to_numpy(float), x.to_numpy(float), lags)
    r["alpha_ann"] = r["alpha"] * ANN
    r["appraisal"] = r["alpha"] / r["resid_sd"] * np.sqrt(ANN)
    return r


def block_bootstrap_sharpe_diff(y: np.ndarray, x: np.ndarray, block: int = 20, n_boot: int = 5000,
                                seed: int = 11) -> tuple[float, float]:
    """Sharpe(y) - Sharpe(x) and the one-sided bootstrap p-value of 'no improvement' (paired blocks)."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    n = len(y)
    nb = int(np.ceil(n / block))
    d = np.empty(n_boot)
    for k in range(n_boot):
        starts = rng.integers(0, n, size=nb)
        idx = ((starts[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]
        d[k] = sharpe(y[idx]) - sharpe(x[idx])
    obs = sharpe(y) - sharpe(x)
    # centre the bootstrap distribution on zero to test H0: no difference
    p = float(((d - d.mean()) >= obs).mean())
    return obs, p


def max_dd(x: np.ndarray) -> float:
    e = np.r_[0.0, np.cumsum(x)]
    return float((np.maximum.accumulate(e) - e).max())
