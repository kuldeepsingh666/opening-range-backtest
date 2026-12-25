"""Run the engine and the statistics on made-up prices. Needs no market data.

    python3 demo.py [--sessions 500] [--seed 1]
"""

from __future__ import annotations

import argparse

from ivb import metrics as M
from ivb import robustness as R
from ivb.strategy import Params, run
from ivb.synthetic import bars as synthetic_bars


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sessions", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    bars = synthetic_bars(args.sessions, args.seed)
    trades = run(bars, Params()).trades
    net = M.pnl_table(trades, M.MC_NATIVE)["net"].to_numpy()
    ev = R.bootstrap_ev(net, n_boot=5000)
    mc = R.monte_carlo(net, n_sims=5000)
    print(f"Made-up random prices, {args.sessions} sessions. This says nothing about the strategy.\n")
    print(f"trades                  {len(net)}")
    print(f"net after costs         ${net.sum():,.0f}")
    print(f"average trade           ${ev['ev']:,.0f}   95% range ${ev['ci'][0]:,.0f} to ${ev['ci'][1]:,.0f}")
    print(f"worst fall to expect    ${mc['dd_pct'][50]:,.0f} (median)   ${mc['dd_pct'][95]:,.0f} (1 in 20)")


if __name__ == "__main__":
    main()
