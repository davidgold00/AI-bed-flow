"""Regression: the saved dashboard contract distinguishes capacity and cash."""
import json
from pathlib import Path

from halvian import ranges

ROOT = Path(__file__).resolve().parents[1]


def test_capacity_value_explanation_matches_saved_contract():
    models = ROOT / "models"
    saved = json.loads((models / "impact_ranges.json").read_text())
    rebuilt = ranges.build(
        json.loads((models / "scenarios.json").read_text()),
        json.loads((models / "plan.json").read_text()),
    )
    assert rebuilt == saved
    hurdle = rebuilt["break_even"]
    assert hurdle["minutes_per_admission"] == 6
    assert "capacity-value" in hurdle["explanation"]
    assert "not realized cash savings" in hurdle["explanation"]
