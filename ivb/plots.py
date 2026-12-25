"""Report figures (matplotlib, static PNG). Styling follows the dataviz reference palette: light surface,
hairline solid grid, 2px lines, categorical slots in fixed order, 10 % washes, one y-axis per panel."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mt  # noqa: E402
import numpy as np  # noqa: E402

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
GHOST = "#c3c2b7"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK, "axes.titlesize": 11,
    "axes.titleweight": "semibold", "axes.titlelocation": "left", "axes.labelsize": 9,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 2.0,
    "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round", "legend.frameon": False,
    "legend.fontsize": 8, "legend.labelcolor": INK2, "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"], "figure.dpi": 110,
})

dollars = mt.FuncFormatter(lambda v, _: f"-${-v / 1000:,.0f}k" if v < 0 else f"${v / 1000:,.0f}k")


def _save(fig, path: Path) -> Path:
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path


def equity_detailed(t, eq_close, eq_hi, eq_lo, path: Path, title: str, capital: float = 100_000.0) -> Path:
    """Figure 2 analog: equity at each bar close, with the intrabar high-low range as a wash."""
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    ax.fill_between(t, capital + eq_lo, capital + eq_hi, color=SLOTS[0], alpha=0.10, linewidth=0)
    ax.plot(t, capital + eq_close, color=SLOTS[0], linewidth=1.4)
    ax.yaxis.set_major_formatter(dollars)
    ax.set_title(title)
    ax.set_ylabel("Equity")
    end = capital + eq_close[-1]
    ax.annotate(f"${end / 1000:,.0f}k", (t[-1], end), xytext=(4, 0), textcoords="offset points",
                fontsize=8, color=INK2, va="center")
    return _save(fig, path)


def runup_drawdown(t, eq, path: Path, title: str) -> Path:
    """Figure 3 analog as two panels on their own axes: cumulative P&L, and drawdown from its peak."""
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    dd = eq - peak
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.4, 4.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    a1.fill_between(t, 0, eq, color=SLOTS[0], alpha=0.10, linewidth=0)
    a1.plot(t, eq, color=SLOTS[0], linewidth=1.4)
    a1.set_title(title)
    a1.set_ylabel("Cumulative P&L")
    a1.yaxis.set_major_formatter(dollars)
    a2.fill_between(t, dd, 0, color=SLOTS[1], alpha=0.10, linewidth=0)
    a2.plot(t, dd, color=SLOTS[1], linewidth=1.2)
    a2.set_ylabel("Drawdown")
    a2.yaxis.set_major_formatter(dollars)
    k = int(np.argmin(dd))
    a2.annotate(f"max {dd[k] / 1000:,.1f}k", (t[k], dd[k]), xytext=(6, -2), textcoords="offset points",
                fontsize=8, color=INK2, va="top")
    return _save(fig, path)


def shuffled_paths(sh: dict, base_path: np.ndarray, path: Path, title: str, n_show: int = 300) -> Path:
    """Figure 5 analog: permutations in gray, the realised order and the two extreme-drawdown orders on top."""
    paths, dds = sh["paths"], sh["dds"]
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    x = np.arange(1, paths.shape[1] + 1)
    for p in paths[:n_show]:
        ax.plot(x, p, color=GHOST, linewidth=0.5, alpha=0.35)
    lo, hi = int(np.argmin(dds)), int(np.argmax(dds))
    ax.plot(x, paths[lo], color=SLOTS[2], linewidth=1.4, label=f"smallest drawdown ${dds[lo]:,.0f}")
    ax.plot(x, paths[hi], color=SLOTS[1], linewidth=1.4, label=f"largest drawdown ${dds[hi]:,.0f}")
    ax.plot(x, base_path, color=SLOTS[0], linewidth=2.0, label=f"realised order ${sh['base_dd']:,.0f}")
    ax.yaxis.set_major_formatter(dollars)
    ax.set_xlabel("Trade number")
    ax.set_ylabel("Cumulative P&L")
    ax.set_title(title)
    ax.legend(loc="upper left")
    return _save(fig, path)


def histogram(values: np.ndarray, marker: float | None, marker_label: str, path: Path, title: str,
              xlabel: str) -> Path:
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.hist(values, bins=70, color=SLOTS[0], alpha=0.85, rwidth=0.9)
    if marker is not None:
        ax.axvline(marker, color=INK2, linewidth=1.2)
        ax.annotate(marker_label, (marker, ax.get_ylim()[1] * 0.92), xytext=(5, 0), textcoords="offset points",
                    fontsize=8, color=INK2)
    ax.xaxis.set_major_formatter(dollars)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Simulations")
    ax.set_title(title)
    return _save(fig, path)


def mc_paths(mc: dict, path: Path, title: str) -> Path:
    """Figures 8-9 analog: 100 bootstrap paths in gray with the median and the 5-95 % band."""
    sp, band = mc["sample_paths"], mc["band"]
    x = np.arange(1, sp.shape[1] + 1)
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    for p in sp:
        ax.plot(x, p, color=GHOST, linewidth=0.5, alpha=0.5)
    ax.fill_between(x, band[0], band[2], color=SLOTS[0], alpha=0.10, linewidth=0, label="5-95 % band")
    ax.plot(x, band[1], color=SLOTS[0], linewidth=2.0, label=f"median, ends ${band[1][-1]:,.0f}")
    ax.yaxis.set_major_formatter(dollars)
    ax.set_xlabel("Trade number")
    ax.set_ylabel("Cumulative P&L")
    ax.set_title(title)
    ax.legend(loc="upper left")
    return _save(fig, path)


def lines(t, series: dict[str, np.ndarray], path: Path, title: str, ylabel: str, money: bool = True,
          end_labels: bool = True) -> Path:
    """Several series on one axis, categorical slots in fixed order, legend + selective end labels."""
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    for k, (name, y) in enumerate(series.items()):
        ax.plot(t, y, color=SLOTS[k], linewidth=1.6 if k else 2.0, label=name)
    if money:
        ax.yaxis.set_major_formatter(dollars)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="upper left")
    return _save(fig, path)


def bars(labels, values, path: Path, title: str, ylabel: str, money: bool = True, color_idx: int = 0) -> Path:
    fig, ax = plt.subplots(figsize=(max(5.0, 0.55 * len(labels) + 2), 3.4))
    x = np.arange(len(labels))
    ax.bar(x, values, width=min(0.6, 0.5), color=SLOTS[color_idx])
    ax.axhline(0, color=AXIS, linewidth=0.8)
    ax.set_xticks(x, labels, rotation=0)
    if money:
        ax.yaxis.set_major_formatter(dollars)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(axis="x", visible=False)
    for xi, v in zip(x, values, strict=False):
        ax.annotate(f"${v / 1000:,.1f}k" if money else f"{v:,.2f}", (xi, v), xytext=(0, 3 if v >= 0 else -10),
                    textcoords="offset points", ha="center", fontsize=7.5, color=INK2)
    return _save(fig, path)


def small_multiples_bars(labels, panels: dict[str, np.ndarray], path: Path, title: str) -> Path:
    """One small bar panel per statistic (each on its own axis), same buckets on x."""
    k = len(panels)
    fig, axes = plt.subplots(1, k, figsize=(3.0 * k, 3.0))
    x = np.arange(len(labels))
    for ax, (name, v) in zip(np.atleast_1d(axes), panels.items(), strict=False):
        ax.bar(x, v, width=0.55, color=SLOTS[0])
        ax.axhline(0, color=AXIS, linewidth=0.8)
        ax.set_xticks(x, labels)
        ax.set_title(name, fontsize=9)
        ax.grid(axis="x", visible=False)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, fontweight="semibold", color=INK)
    return _save(fig, path)
