"""The PDF's statistical battery (§05-§09) on a trade list.

* §05 shuffled trades: 1,000 permutations of the trade order, closed-equity max drawdown of each.
* §06 expected value: 20,000 bootstrap resamples of the trades, EV in $ and in R ($1,500 per R, as the
  PDF), percentile 95 % CI, one-tailed P(EV <= 0).
* §07 Monte Carlo: 20,000 paths of N trades drawn with replacement; max drawdown and terminal P&L.
* §04 binomial CI of the hit rate (normal approximation, which is what the PDF's [55.0 %, 61.7 %] is).
* §09 "next checks": non-overlapping 12-month windows, +1/+2 tick slippage stress, P&L by regime.
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

from . import metrics as M
from .data import POINT_VALUE, TICK, Bars

R_DOLLARS = 1500.0   # PDF §07: "$ per 1R: $1,500"


def max_dd_paths(paths: np.ndarray) -> np.ndarray:
    """Max drawdown of each row of cumulative P&L paths (starting from 0)."""
    z = np.concatenate([np.zeros((paths.shape[0], 1)), paths], axis=1)
    return (np.maximum.accumulate(z, axis=1) - z).max(axis=1)


def shuffle(net: np.ndarray, n_perm: int = 1000, seed: int = 5) -> dict:
    rng = np.random.default_rng(seed)
    perms = np.array([rng.permutation(net) for _ in range(n_perm)])
    paths = np.cumsum(perms, axis=1)
    dds = max_dd_paths(paths)
    base = float(max_dd_paths(np.cumsum(net)[None, :])[0])
    return {
        "n_perm": n_perm,
        "base_dd": base,
        "min_dd": float(dds.min()),
        "max_dd": float(dds.max()),
        "p05": float(np.percentile(dds, 5)),
        "p50": float(np.percentile(dds, 50)),
        "p95": float(np.percentile(dds, 95)),
        "base_pct_rank": float((dds < base).mean()),
        "all_positive": bool((paths[:, -1] > 0).all()),
        "paths": paths,
        "dds": dds,
    }


def bootstrap_ev(net: np.ndarray, n_boot: int = 20_000, r_dollars: float = R_DOLLARS, seed: int = 6) -> dict:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(net), size=(n_boot, len(net)))
    means = net[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {
        "n": len(net),
        "ev": float(net.mean()),
        "ev_r": float(net.mean() / r_dollars),
        "ci": (float(lo), float(hi)),
        "ci_r": (float(lo / r_dollars), float(hi / r_dollars)),
        "p_le0": float((means <= 0).mean()),
        "means": means,
    }


def monte_carlo(net: np.ndarray, n_sims: int = 20_000, n_trades: int | None = None, seed: int = 7,
                dd_threshold: float = 15_000.0) -> dict:
    rng = np.random.default_rng(seed)
    n_trades = n_trades or len(net)
    dds = np.empty(n_sims)
    term = np.empty(n_sims)
    keep = 100
    sample_paths = None
    q = np.empty((3, n_trades))
    # chunked to bound memory; percentiles of the path band are taken on the first 5,000 paths
    band_paths = []
    for k in range(0, n_sims, 2000):
        m = min(2000, n_sims - k)
        paths = np.cumsum(net[rng.integers(0, len(net), size=(m, n_trades))], axis=1)
        dds[k:k + m] = max_dd_paths(paths)
        term[k:k + m] = paths[:, -1]
        if sample_paths is None:
            sample_paths = paths[:keep].copy()
        if k < 5000:
            band_paths.append(paths)
    bp = np.concatenate(band_paths)
    q[0], q[1], q[2] = np.percentile(bp, [5, 50, 95], axis=0)
    pct = [50, 75, 90, 95, 99]
    return {
        "n_sims": n_sims,
        "n_trades": n_trades,
        "dd_pct": dict(zip(pct, np.percentile(dds, pct), strict=True)),
        "term_pct": dict(zip(pct, np.percentile(term, pct), strict=True)),
        "p_dd_ge": float((dds >= dd_threshold).mean()),
        "dd_threshold": dd_threshold,
        "dds": dds,
        "term": term,
        "sample_paths": sample_paths,
        "band": q,
    }


def binom_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    se = np.sqrt(p * (1 - p) / n)
    return p - z * se, p + z * se


def chance_to_notice(edge: float, sd: float, n_trades: float, alpha: float = 0.05) -> float:
    """Chance that a one-sided test on ``n_trades`` new trades notices that an average of ``edge`` has gone to zero.

    Normal approximation. It takes ``edge`` as known exactly, so the real chance is lower.
    """
    z = NormalDist()
    return z.cdf(edge * np.sqrt(n_trades) / sd - z.inv_cdf(1 - alpha))


def trades_to_notice(edge: float, sd: float, power: float = 0.8, alpha: float = 0.05) -> float:
    """New trades needed before ``chance_to_notice`` reaches ``power``."""
    z = NormalDist()
    return ((z.inv_cdf(1 - alpha) + z.inv_cdf(power)) * sd / edge) ** 2


def windows(pt: pd.DataFrame, start, end, months: int = 12, n_boot: int = 5000, seed: int = 8) -> pd.DataFrame:
    """Non-overlapping windows of ``months`` from ``start``: trades, net, PF, hit rate, EV and its 95 % CI."""
    rng = np.random.default_rng(seed)
    rows = []
    s = pd.Timestamp(start)
    e = pd.Timestamp(end)
    while s < e:
        w_end = min(s + pd.DateOffset(months=months), e)
        d = pt[(pt["day"] >= s) & (pt["day"] < w_end)]
        x = d["net"].to_numpy(float)
        if len(x):
            means = x[rng.integers(0, len(x), size=(n_boot, len(x)))].mean(axis=1)
            gl = -x[x < 0].sum()
            rows.append({"from": s.date(), "to": (w_end - pd.Timedelta(days=1)).date(), "trades": len(x),
                         "net": x.sum(), "PF": x[x > 0].sum() / gl if gl else np.inf,
                         "win %": 100 * (x > 0).mean(), "EV $": x.mean(),
                         "EV 2.5 %": np.percentile(means, 2.5), "EV 97.5 %": np.percentile(means, 97.5),
                         "full window": (w_end - s).days >= 360})
        s = w_end
    return pd.DataFrame(rows)


def slippage_stress(tr: pd.DataFrame, base: M.Costs, extra_ticks=(0, 1, 2), n_boot: int = 20_000,
                    seed: int = 9) -> pd.DataFrame:
    rows = []
    for k in extra_ticks:
        c = M.Costs(base.commission_side, base.slippage_fill + k * TICK * POINT_VALUE, base.per_trade)
        x = M.pnl_table(tr, c)["net"].to_numpy(float)
        b = bootstrap_ev(x, n_boot=n_boot, seed=seed)
        rows.append({"extra ticks / fill": k, "slippage $/fill": c.slippage_fill, "net": x.sum(),
                     "EV $": b["ev"], "EV 2.5 %": b["ci"][0], "EV 97.5 %": b["ci"][1], "P(EV<=0)": b["p_le0"],
                     "PF": x[x > 0].sum() / -x[x < 0].sum()})
    return pd.DataFrame(rows)


def morning_rv(bars: Bars, a: int = 830, b: int = 900) -> pd.Series:
    """Realized volatility (points) of 1-minute log returns inside the opening range, per exchange date.

    Known at 09:00 CT, before the first possible entry, so it is a legitimate regime label.
    """
    t = bars.m_t
    hh = t.hour * 100 + t.minute
    mask = (hh >= a) & (hh < b)
    c = bars.m_c
    r = np.diff(np.log(c), prepend=np.nan)
    d = pd.DataFrame({"ymd": (t.year * 10000 + t.month * 100 + t.day)[mask], "r2": r[mask] ** 2})
    rv = np.sqrt(d.groupby("ymd")["r2"].sum())
    return rv


def by_bucket(pt: pd.DataFrame, label: pd.Series, q: int = 5, name: str = "bucket") -> pd.DataFrame:
    """Trades grouped into quantile buckets of ``label`` (indexed like ``pt``)."""
    b = pd.qcut(label, q, labels=[f"Q{i + 1}" for i in range(q)])
    g = pt.groupby(b, observed=True)
    out = pd.DataFrame({
        "trades": g.size(),
        "net $": g["net"].sum(),
        "EV $": g["net"].mean(),
        "win %": g["net"].apply(lambda x: 100 * (x > 0).mean()),
        "EV (R, own stop)": g.apply(lambda x: (x["pts"] / x["risk_pts"]).mean()),
        "avg stop (pts)": g["risk_pts"].mean(),
    })
    out.index.name = name
    return out
