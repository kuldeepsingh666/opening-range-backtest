"""What the website publishes: right numbers, and nothing that is licensed."""

from __future__ import annotations

import json
import subprocess

import pandas as pd
import pytest

from scripts.export_site_data import ROOT, TARGET, export


@pytest.fixture
def trades():
    return pd.DataFrame({
        "day": ["2021-01-05", "2026-04-15", "2026-04-16"], "reason": ["TP", "SL", "EOD"],
        "px_in": [100.0, 200.0, 300.0], "px_out": [110.0, 190.0, 299.0],
        "risk_pts": [10.0, 30.0, 15.0], "gross": [200.0, -200.0, -20.0]})


def test_export_keeps_only_results(trades):
    data = export(trades)
    assert data["published_trades"] == 2
    assert data["trades"] == [["2021-01", 200.0, 1, 1.5], ["2026-04", -200.0, 2, 0.5], ["2026-04", -20.0, 2, 1.0]]


def test_the_published_file_matches_the_report():
    data = json.loads(TARGET.read_text())
    first = data["trades"][:data["published_trades"]]
    assert set(data) == {"published_trades", "columns", "trades"}
    assert (len(first), sum(t[1] for t in first)) == (852, 166_590.0)
    assert max(t[1] for t in first) == 9_825.0 and min(t[1] for t in first) == -8_525.0


def test_no_price_files_are_in_git():
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    assert not [f for f in files if f.endswith((".csv", ".parquet", ".zst", ".pdf"))]
