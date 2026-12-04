"""Offline repository hygiene, mubit_bsm removal, mubit_poker isolation, 4A brand, and CI tests."""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _iter_text_files() -> list[Path]:
    exts = {".py", ".md", ".json", ".yml", ".yaml", ".toml"}
    out: list[Path] = []
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file():
            continue
        if ".git" in p.parts or ".venv" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix in exts:
            out.append(p)
    return sorted(out)


def test_mubit_bsm_removed_from_systems_and_results() -> None:
    assert not (REPO_ROOT / "systems" / "mubit_bsm").exists()
    assert not (
        REPO_ROOT / "results" / "blind_spectrum_monitoring" / "mubit-bsm-registry-3.5flash.json.gz"
    ).exists()
    assert not (
        REPO_ROOT / "results" / "blind_spectrum_monitoring" / "mubit-bsm-v4-3.5flash.json.gz"
    ).exists()

    genuine_bsm = REPO_ROOT / "results" / "blind_spectrum_monitoring" / "mubit-bsm-3.5flash.json.gz"
    assert genuine_bsm.exists()
    with gzip.open(genuine_bsm) as f:
        data = json.load(f)
    assert data["summary"]["system"]["name"] == "mubit_genai"


def test_no_hardcoded_bsm_solver_or_podium_claims() -> None:
    forbidden_solver_patterns = [
        r"BSM_SYSTEM_PROMPT",
        r"_infer_grid_channels",
        r"slot\s*\*\s*24",
        r"7\.5\s*MHz",
    ]
    for p in (REPO_ROOT / "systems").rglob("*.py"):
        text = p.read_text()
        assert "mubit_bsm" not in text, f"Found mubit_bsm in {p}"
        for pat in forbidden_solver_patterns:
            assert not re.search(pat, text), f"Found forbidden BSM solver pattern {pat} in {p}"

    for p in (REPO_ROOT / "scripts").rglob("*.py"):
        text = p.read_text()
        assert "pre_migration_gain_mem0" not in text, f"Found Mem0 fallback in {p}"
        for pat in forbidden_solver_patterns:
            assert not re.search(pat, text), f"Found forbidden pattern {pat} in {p}"

    forbidden_claims = [
        r"sweeps the podium",
        r"\+30\.1",
        r"56 of 60",
        r"30/30 on Gemini 3\.7",
        r"No other system is positive on all six",
        r"The entire podium",
    ]
    for p in _iter_text_files():
        if p.parent.name == "tests":
            continue
        text = p.read_text()
        for pat in forbidden_claims:
            assert not re.search(pat, text, re.IGNORECASE), (
                f"Found inflated/unverified claim {pat!r} in {p}"
            )


def test_deleted_bsm_and_fabricated_charts_absent() -> None:
    removed = [
        "charts/chart2_bsm_learning_curve.png",
        "charts/chart3_optimization_progression.png",
        "charts/chart4_per_run_consistency.png",
        "charts/token_savings_data.json",
        "charts/token_savings_bars.png",
        "charts/token_savings_dashboard.png",
        "charts/token_savings_hero.png",
    ]
    for rel in removed:
        assert not (REPO_ROOT / rel).exists(), f"Stale artifact still present: {rel}"


def test_mubit_poker_isolated_and_annotated() -> None:
    poker_py = (REPO_ROOT / "systems" / "mubit_poker" / "system.py").read_text()
    assert "MAX_SESSION_MESSAGES = 120" in poker_py
    assert "google-genai" in poker_py
    assert "excluded" in poker_py.lower()
    assert "LiteLLM" not in poker_py

    readme = (REPO_ROOT / "README.md").read_text()
    assert "Experimental: Session-Stateful ICL Hybrid (`mubit_poker`)" in readme
    assert "MAX_SESSION_MESSAGES = 120" in readme
    # Ensure README does not claim mubit_poker uses LiteLLM
    for line in readme.splitlines():
        if "mubit_poker" in line and "|" in line:
            assert "LiteLLM" not in line


def test_4a_brand_and_glossary_hygiene() -> None:
    forbidden_terms = [
        r"Middleware",
        r"MuBit",
        r"\bLane\b",
        r"\bProject\b",
        r"\bcalibrat\w*",
        r"\bricedb\b",
        r"adapter family",
        r"fresh Mubit instance",
        r"wipe the data dir",
    ]
    for p in _iter_text_files():
        if p.parent.name == "tests":
            continue
        text = p.read_text()
        for pat in forbidden_terms:
            assert not re.search(pat, text), f"4A glossary violation {pat!r} in {p}"


def test_github_workflows_strictly_ubuntu_latest() -> None:
    wf_dir = REPO_ROOT / ".github" / "workflows"
    workflows = list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))
    assert workflows, "Expected at least one GitHub Actions workflow"
    for wf in workflows:
        text = wf.read_text()
        assert "self-hosted" not in text.lower(), f"Public repo workflow {wf} must not use self-hosted"
        runs_on = re.findall(r"runs-on:\s*(\S+)", text)
        assert runs_on, f"Workflow {wf} has no runs-on"
        assert all(r == "ubuntu-latest" for r in runs_on), f"Unexpected runner in {wf}: {runs_on}"
