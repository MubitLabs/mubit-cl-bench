"""Offline arithmetic and schema consistency tests for cost tables and chart JSONs."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_suite_costs_json_arithmetic_and_caching_note() -> None:
    sc = json.loads((REPO_ROOT / "results" / "suite_costs.json").read_text())

    assert "cached_input_tokens were 0 in these runs" not in sc["note"]
    assert "3,654,502" in sc["note"]
    assert "6,020,864" in sc["note"]

    for suite_name, suite in sc["suites"].items():
        assert "blind_spectrum_monitoring" not in suite["tasks"], (
            f"mubit_bsm BSM row still in {suite_name}"
        )
        assert suite["tasks_included"] == 5
        assert len(suite["tasks"]) == 5

        rates = suite["rates_per_mtok"]
        tot_in = sum(t["mean_input_tokens_per_run"] for t in suite["tasks"].values())
        tot_cached = sum(t["mean_cached_tokens_per_run"] for t in suite["tasks"].values())
        tot_out = sum(t["mean_output_tokens_per_run"] for t in suite["tasks"].values())
        tot_cost = sum(t["mean_cost_usd_per_run"] for t in suite["tasks"].values())

        assert suite["suite_input_tokens_per_run"] == tot_in
        assert suite["suite_cached_tokens_per_run"] == tot_cached
        assert suite["suite_output_tokens_per_run"] == tot_out
        assert round(tot_cost, 2) == suite["suite_cost_usd"]

        if suite_name != "mubit-gemini-3.1-pro-preview":
            for tname, t in suite["tasks"].items():
                uncached = t["mean_input_tokens_per_run"] - t["mean_cached_tokens_per_run"]
                calc = (
                    uncached * rates["input"]
                    + t["mean_cached_tokens_per_run"] * rates["cache_read"]
                    + t["mean_output_tokens_per_run"] * rates["output"]
                ) / 1e6
                assert abs(calc - t["mean_cost_usd_per_run"]) < 0.0005, (
                    f"{suite_name}.{tname}: expected {calc:.4f}, got {t['mean_cost_usd_per_run']}"
                )
        else:
            assert "implicit_cache" in suite.get("accounting_note", "")

    assert sc["suites"]["mubit-gpt-5.4"]["suite_cached_tokens_per_run"] == 3_654_502
    assert sc["suites"]["mubit-gpt-5.4-mini"]["suite_cached_tokens_per_run"] == 6_020_864


def test_cost_tables_md_matches_suite_costs() -> None:
    sc = json.loads((REPO_ROOT / "results" / "suite_costs.json").read_text())
    md = (REPO_ROOT / "results" / "cost_tables.md").read_text()

    assert "cached_input_tokens were 0 in these runs" not in md
    for term in ("Pure Proxy", "Learnings", "payg", "EconomicsGuard"):
        assert term in md, f"Missing Core Mubit economics term {term!r} in cost_tables.md"

    for suite in sc["suites"].values():
        expected_str = f"${suite['suite_cost_usd']:.2f}"
        assert expected_str in md, f"Missing suite total {expected_str} in cost_tables.md"


def test_chart_data_json_and_token_savings_consistency() -> None:
    sc = json.loads((REPO_ROOT / "results" / "suite_costs.json").read_text())
    cd = json.loads((REPO_ROOT / "chart_data.json").read_text())

    for sub_key, sc_key in (("mubit-gemini-3.7", "mubit-gemini-3.7"), ("mubit-gpt-5.4", "mubit-gpt-5.4")):
        sub = cd["submissions"][sub_key]
        assert "blind_spectrum_monitoring" not in sub["tasks"]
        assert "rank" not in sub["aggregate"]
        assert sub["aggregate"]["tasks_included"] == 5
        assert len(sub["tasks"]) == 5

        rewards = [t["normalized_reward_mean"] for t in sub["tasks"].values()]
        assert sub["aggregate"]["normalized_reward_mean"] == round(sum(rewards) / len(rewards), 4)
        assert round(sub["aggregate"]["total_cost_usd_mean"], 2) == sc["suites"][sc_key]["suite_cost_usd"]
        assert sub["aggregate"]["total_cost_usd_mean"] > 0

    assert len(cd["chart_1_five_task_comparison"]["data"]) == 5
    assert "bsm" not in cd["cost_anatomy"]["mubit_gemini37"]["per_task"]
    assert "bsm" not in cd["cost_anatomy"]["mubit_gpt54"]["per_task"]
    assert cd["cost_anatomy"]["mubit_gemini37"]["total"]["total"] == 17.84
    assert cd["cost_anatomy"]["mubit_gpt54"]["total"]["total"] == 13.55

    measured = json.loads((REPO_ROOT / "charts" / "token_savings_measured.json").read_text())
    assert len(measured["per_task"]) == 5
    assert all(r["task"] != "blind_spectrum_monitoring" for r in measured["per_task"])
    assert sum(r["icl_gpt54_input_tokens"] for r in measured["per_task"]) == (
        measured["suite_totals"]["icl_gpt54_input_tokens_per_run"]
    )
    assert sum(r["mubit_gpt54_input_tokens"] for r in measured["per_task"]) == (
        measured["suite_totals"]["mubit_gpt54_input_tokens_per_run"]
    )
    assert measured["suite_totals"]["mubit_gpt54_input_tokens_per_run"] == (
        sc["suites"]["mubit-gpt-5.4"]["suite_input_tokens_per_run"]
    )
    assert measured["suite_totals"]["mubit_gemini37_input_tokens_per_run"] == (
        sc["suites"]["mubit-gemini-3.7"]["suite_input_tokens_per_run"]
    )

    gen = json.loads((REPO_ROOT / "charts" / "token_savings_generalized.json").read_text())
    assert "calibration" not in gen
    assert "anchor" in gen
