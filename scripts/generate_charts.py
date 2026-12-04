#!/usr/bin/env python3
"""
Generate verified, non-BSM chart images for Mubit CL-Bench.

Outputs PNG files at 300 DPI directly from ``chart_data.json`` and
``charts/token_savings_{measured,generalized,by_runs}.json`` (excluding removed
``mubit_bsm`` entries and avoiding fabricated baselines).

Usage:
    uv run --with matplotlib --with numpy python3 scripts/generate_charts.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO / "charts"
OUTPUT_DIR.mkdir(exist_ok=True)

with open(REPO / "chart_data.json") as f:
    DATA = json.load(f)

with open(OUTPUT_DIR / "token_savings_measured.json") as f:
    MEASURED_DATA = json.load(f)

with open(OUTPUT_DIR / "token_savings_generalized.json") as f:
    GENERALIZED_DATA = json.load(f)

with open(OUTPUT_DIR / "token_savings_by_runs.json") as f:
    BY_RUNS_DATA = json.load(f)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Inter", "Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 11,
    "axes.titlesize": 13.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.18,
})

COLORS = {
    "mubit_g37": "#2563eb",
    "mubit_gpt54": "#0891b2",
    "official": "#94a3b8",
    "green": "#059669",
    "grid": "#e2e8f0",
}


def chart_1_five_task_comparison() -> None:
    """Grouped bar chart of the five verified non-BSM CL-Bench tasks."""
    d = DATA["chart_1_five_task_comparison"]
    rows = d["data"]
    systems = ["Best official", "Mubit · gemini-3.7", "Mubit · gpt-5.4"]
    colors = [COLORS["official"], COLORS["mubit_g37"], COLORS["mubit_gpt54"]]

    x = np.arange(len(rows))
    width = 0.25

    fig, ax = plt.subplots(figsize=(12, 5.6))

    for i, sys_name in enumerate(systems):
        vals = [row[sys_name] for row in rows]
        xpos = x + (i - 1) * width
        bars = ax.bar(
            xpos,
            vals,
            width,
            label=sys_name,
            color=colors[i],
            edgecolor="white",
            linewidth=0.6,
        )
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.012,
                f"{val:+.3f}",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color="#1e293b",
            )

    ax.axhline(y=0, color="#475569", linewidth=0.8)
    ax.set_ylabel(d["y_axis"])
    ax.set_ylim(0, 0.90)
    ax.set_title(d["title"], pad=16)
    ax.set_xticks(x)
    ax.set_xticklabels([row["task"].replace(" ", "\n", 1) for row in rows], fontsize=10)
    ax.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.5)
    ax.set_axisbelow(True)

    fig.text(
        0.5,
        -0.02,
        d["subtitle"],
        ha="center",
        fontsize=8.5,
        color="#475569",
    )

    fig.savefig(OUTPUT_DIR / "chart1_gain_comparison.png", facecolor="white")
    plt.close()
    print("✓ chart1_gain_comparison.png")


def chart_token_savings_measured() -> None:
    """Horizontal log-scale comparison of measured GPT-5.4 input tokens (5 non-BSM tasks)."""
    tasks = sorted(MEASURED_DATA["per_task"], key=lambda r: r["icl_gpt54_input_tokens"])
    labels = [r["task"].replace("_", " ") for r in tasks]
    icl_m = [r["icl_gpt54_input_tokens"] / 1e6 for r in tasks]
    mubit_m = [r["mubit_gpt54_input_tokens"] / 1e6 for r in tasks]
    saved = [r["saved_pct"] for r in tasks]

    y = np.arange(len(tasks))
    height = 0.36

    fig, ax = plt.subplots(figsize=(11, 5.8))
    ax.barh(
        y - height / 2,
        icl_m,
        height,
        color=COLORS["official"],
        label="ICL · GPT-5.4 (full context replay)",
    )
    ax.barh(
        y + height / 2,
        mubit_m,
        height,
        color=COLORS["mubit_g37"],
        label="Mubit · GPT-5.4 (Learnings retrieval)",
    )

    for yi, x_icl, pct in zip(y, icl_m, saved):
        ax.text(
            x_icl * 1.07,
            yi - height / 2,
            f"−{pct:.0f}%",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color=COLORS["green"],
        )

    ax.set_xscale("log")
    ax.set_xlim(0.2, 28)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=10.5)
    ax.set_xlabel("Mean input tokens per run (millions, log scale)")
    ax.set_title(MEASURED_DATA["title"], pad=12)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#e2e8f0")
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.5)
    ax.set_axisbelow(True)

    totals = MEASURED_DATA["suite_totals"]
    icl_tot = totals["icl_gpt54_input_tokens_per_run"] / 1e6
    mubit_tot = totals["mubit_gpt54_input_tokens_per_run"] / 1e6
    fig.text(
        0.5,
        -0.02,
        f"5-task total: {icl_tot:.2f}M to {mubit_tot:.2f}M input tokens per run "
        f"({totals['saved_pct']:.1f}% reduction; excludes removed mubit_bsm)",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )

    fig.savefig(OUTPUT_DIR / "token_savings_measured.png", facecolor="white")
    plt.close()
    print("✓ token_savings_measured.png")


def chart_token_savings_generalized() -> None:
    """Cumulative input token projection anchored to the 5 verified non-BSM tasks."""
    anchor = GENERALIZED_DATA["anchor"]
    per_task = anchor["per_task_context_m_tokens"]
    growth = anchor["history_growth_m_tokens_per_task"]
    mubit_per_task = anchor["mubit_per_task_m_tokens"]

    ns = np.arange(1, 41)
    replay = per_task * ns + growth * ns * (ns - 1) / 2.0
    mubit = mubit_per_task * ns

    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    ax.plot(
        ns,
        replay,
        color=COLORS["official"],
        linewidth=2.6,
        label="Without memory — context replay (quadratic)",
    )
    ax.plot(
        ns,
        mubit,
        color=COLORS["mubit_g37"],
        linewidth=2.6,
        label="With Mubit — fixed Learnings retrieval (linear)",
    )
    ax.fill_between(ns, mubit, replay, color="#dbeafe", alpha=0.45)

    for dp in GENERALIZED_DATA["datapoints"]:
        t = dp["tasks"]
        ax.scatter([t], [dp["replay_m"]], color=COLORS["official"], s=36, zorder=4)
        ax.scatter([t], [dp["mubit_m"]], color=COLORS["mubit_g37"], s=36, zorder=4)
        if "saved_pct" in dp:
            mid = np.sqrt(dp["replay_m"] * dp["mubit_m"])
            ax.text(
                t,
                mid,
                f"−{dp['saved_pct']:.0f}%",
                ha="center",
                va="center",
                fontsize=9.5,
                fontweight="bold",
                color=COLORS["green"],
            )

    ax.set_yscale("log")
    ax.set_xlabel("Sequential tasks completed")
    ax.set_ylabel("Cumulative input tokens (millions)")
    ax.set_title("Token Savings — memory vs re-reading history", pad=12)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#e2e8f0")
    ax.grid(True, which="major", color=COLORS["grid"], linewidth=0.5)
    ax.set_axisbelow(True)

    mp = anchor["measured_point"]
    fig.text(
        0.5,
        -0.02,
        f"Anchored to the {mp['tasks']} verified non-BSM CL-Bench tasks: at N={mp['tasks']}, "
        f"{mp['icl_m_tokens']:.1f}M vs {mp['mubit_m_tokens']:.1f}M (−81.9%).",
        ha="center",
        fontsize=8.5,
        color="#475569",
    )

    fig.savefig(OUTPUT_DIR / "token_savings_generalized.png", facecolor="white")
    plt.close()
    print("✓ token_savings_generalized.png")


def chart_token_savings_by_runs() -> None:
    """Cumulative input token projection over N sequential runs (N*(N-1)/2 prior replay)."""
    dps = BY_RUNS_DATA["datapoints"]
    runs = np.array([dp["runs"] for dp in dps])
    without_mem = np.array([dp["without_memory"] for dp in dps]) / 1e6
    with_mubit = np.array([dp["with_mubit"] for dp in dps]) / 1e6
    final_pct = dps[-1]["savings_pct"]

    fig, ax = plt.subplots(figsize=(11, 6.2))
    ax.plot(
        runs,
        without_mem,
        color="#ef4444",
        linewidth=2.8,
        label="Without Memory (Full Context Replay)",
    )
    ax.plot(
        runs,
        with_mubit,
        color="#2563eb",
        linewidth=2.8,
        label="With Mubit Memory",
    )
    ax.fill_between(
        runs,
        with_mubit,
        without_mem,
        color="#dbeafe",
        alpha=0.55,
        label="Tokens Saved",
    )

    ax.set_xlim(-2, 104)
    ax.set_ylim(-0.6, 28.0)
    yticks = [0, 5, 10, 15, 20, 25]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["0K" if y == 0 else f"{y}M" for y in yticks])
    ax.set_xlabel(BY_RUNS_DATA.get("x_axis_label", "Number of Runs"))
    ax.set_ylabel("Cumulative Input Tokens")
    fig.suptitle(
        "Cumulative Token Consumption: Mubit Memory vs Full Context Replay",
        fontsize=13.5,
        fontweight="bold",
        y=0.98,
    )
    ax.set_title(
        "Without memory, each run re-sends all prior run history (O(n²) growth). "
        "Mubit retrieves fixed-size lessons (O(n) growth).",
        fontsize=9.5,
        fontweight="normal",
        style="italic",
        color="#475569",
        pad=12,
    )

    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=10)
    ax.grid(True, color=COLORS["grid"], linewidth=0.5)
    ax.set_axisbelow(True)

    # Callout badge in the shaded savings region
    ax.text(
        62,
        4.2,
        f"{final_pct:.1f}%\nTokens Saved",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#047857",
        bbox={
            "boxstyle": "round,pad=0.6",
            "facecolor": "#d1fae5",
            "edgecolor": "#34d399",
            "linewidth": 1.2,
        },
    )

    # End-point annotations
    ax.text(
        96,
        without_mem[-1] + 0.6,
        f"{without_mem[-1]:.2f}M tokens",
        ha="right",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color="#dc2626",
    )
    ax.text(
        98,
        with_mubit[-1] + 0.45,
        f"{int(dps[-1]['with_mubit'] / 1000)}K tokens",
        ha="right",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color="#2563eb",
    )

    fig.savefig(OUTPUT_DIR / "token_savings_by_runs.png", facecolor="white")
    plt.close()
    print("✓ token_savings_by_runs.png")


if __name__ == "__main__":
    print(f"Generating charts to {OUTPUT_DIR}/\n")
    chart_1_five_task_comparison()
    chart_token_savings_measured()
    chart_token_savings_generalized()
    chart_token_savings_by_runs()
    print(f"\nDone. Charts saved to {OUTPUT_DIR}/")
