
"""
Smart Grid Energy Load Balancing
Combined Visualization Module

Run from project root:
    python -m src.PLOTS

This script:
1. Reads existing experiment CSV files.
2. Removes old PNG plots from report/plots.
3. Generates 4 combined visualization figures.
4. Does NOT rerun experiments or modify CSV files.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ============================================================
# 1. PATHS AND CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RESULTS_DIR = ROOT / "results"
OUTPUT_DIR = ROOT / "report" / "plots"

SCENARIO_LABELS = {
    "no_solar_unoptimised": "No Solar\nUnoptimised",
    "no_solar_optimised": "No Solar\nOptimised",
    "solar_summer_optimised": "Solar\nSummer",
    "solar_winter_optimised": "Solar\nWinter",
    "dual_ev_solar_optimised": "Dual EV\n+ Solar",
}

ALGORITHMS = ["Baseline", "GA", "MA"]


# ============================================================
# 2. DATA LOADING AND PREPARATION
# ============================================================

def read_results():

    summary_path = RESULTS_DIR / "summary.csv"
    runs_path = RESULTS_DIR / "results.csv"

    if not summary_path.exists():
        raise FileNotFoundError(
            f"Missing file: {summary_path}"
        )

    if not runs_path.exists():
        raise FileNotFoundError(
            f"Missing file: {runs_path}"
        )

    summary = pd.read_csv(summary_path)
    runs = pd.read_csv(runs_path)

    if summary.empty or runs.empty:
        raise ValueError("One of the CSV files is empty.")

    summary["generations"] = pd.to_numeric(
        summary["generations"], errors="coerce"
    )

    runs["generations"] = pd.to_numeric(
        runs["generations"], errors="coerce"
    )

    summary["algorithm"] = (
        summary["algorithm"].astype(str).str.strip()
    )

    runs["algorithm"] = (
        runs["algorithm"].astype(str).str.strip()
    )

    return summary, runs


def validate_data(summary, runs):

    required_summary = {
        "scenario",
        "algorithm",
        "generations",
        "fitness_mean",
        "cost_mean",
        "time_mean_sec",
    }

    required_runs = {
        "scenario",
        "algorithm",
        "generations",
        "peak_grid",
        "co2",
    }

    missing_summary = required_summary - set(summary.columns)
    missing_runs = required_runs - set(runs.columns)

    if missing_summary:
        raise ValueError(
            f"summary.csv is missing: {sorted(missing_summary)}"
        )

    if missing_runs:
        raise ValueError(
            f"results.csv is missing: {sorted(missing_runs)}"
        )

    available = set(summary["scenario"].dropna())

    missing_scenarios = (
        set(SCENARIO_LABELS.keys()) - available
    )

    if missing_scenarios:
        raise ValueError(
            "These scenarios are missing from summary.csv: "
            f"{sorted(missing_scenarios)}"
        )


def prepare_output_folder():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def remove_old_plots():

    old_plots = list(OUTPUT_DIR.glob("*.png"))

    for plot in old_plots:
        plot.unlink()

    print(f"Removed {len(old_plots)} old PNG plots.")


def save_figure(fig, filename):

    fig.tight_layout()

    output_path = OUTPUT_DIR / filename

    fig.savefig(
        output_path,
        dpi=200,
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"Saved: {output_path.relative_to(ROOT)}")


# ============================================================
# 3. GET FINAL RESULTS
# ============================================================

def get_final_summary_metric(
    summary,
    metric,
    scenario,
    algorithm,
):
    """
    Get the final result for one scenario and algorithm.

    For GA and MA, use the highest available generation count.
    For Baseline, average its available baseline rows.
    """

    data = summary[
        (summary["scenario"] == scenario)
        & (summary["algorithm"] == algorithm)
    ].copy()

    if data.empty:
        return np.nan

    data[metric] = pd.to_numeric(
        data[metric], errors="coerce"
    )

    data = data.dropna(subset=[metric])

    if data.empty:
        return np.nan

    if algorithm != "Baseline":

        data = data.dropna(subset=["generations"])

        if data.empty:
            return np.nan

        final_generation = data["generations"].max()

        data = data[
            data["generations"] == final_generation
        ]

    return data[metric].mean()


def get_final_run_metric(
    runs,
    metric,
    scenario,
    algorithm,
):
    """
    Get the final average metric from results.csv.

    GA and MA use their highest available generation.
    Baseline uses all available baseline records.
    """

    data = runs[
        (runs["scenario"] == scenario)
        & (runs["algorithm"] == algorithm)
    ].copy()

    if data.empty:
        return np.nan

    data[metric] = pd.to_numeric(
        data[metric], errors="coerce"
    )

    data = data.dropna(subset=[metric])

    if data.empty:
        return np.nan

    if algorithm != "Baseline":

        data = data.dropna(subset=["generations"])

        if data.empty:
            return np.nan

        final_generation = data["generations"].max()

        data = data[
            data["generations"] == final_generation
        ]

    return data[metric].mean()


def build_comparison_table(
    summary,
    runs,
    metric,
    source,
):
    """
    Build a table:
        Rows = scenarios
        Columns = Baseline, GA, MA
    """

    result = pd.DataFrame(
        index=list(SCENARIO_LABELS.keys()),
        columns=ALGORITHMS,
        dtype=float,
    )

    for scenario in SCENARIO_LABELS:

        for algorithm in ALGORITHMS:

            if source == "summary":

                value = get_final_summary_metric(
                    summary,
                    metric,
                    scenario,
                    algorithm,
                )

            else:

                value = get_final_run_metric(
                    runs,
                    metric,
                    scenario,
                    algorithm,
                )

            result.loc[scenario, algorithm] = value

    return result


# ============================================================
# 4. COST COMPARISON
# ============================================================

def plot_cost_comparison(summary, runs):

    cost_data = build_comparison_table(
        summary,
        runs,
        metric="cost_mean",
        source="summary",
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    cost_data.rename(
        index=SCENARIO_LABELS
    ).plot(
        kind="bar",
        ax=ax,
        width=0.75,
    )

    ax.set_title(
        "Electricity Cost Comparison Across Scenarios",
        fontsize=14,
        fontweight="bold",
    )

    ax.set_xlabel("Scenario")
    ax.set_ylabel("Mean Electricity Cost")

    ax.tick_params(axis="x", rotation=0)

    ax.grid(
        axis="y",
        alpha=0.3,
    )

    ax.legend(title="Method")

    save_figure(
        fig,
        "01_cost_comparison_all_scenarios.png",
    )


# ============================================================
# 5. FITNESS CONVERGENCE
# ============================================================

def plot_fitness_convergence(summary):

    scenarios = list(SCENARIO_LABELS.keys())

    fig, axes = plt.subplots(
        2,
        3,
        figsize=(15, 9),
    )

    axes = axes.flatten()

    for index, scenario in enumerate(scenarios):

        ax = axes[index]

        data = summary[
            (summary["scenario"] == scenario)
            & (summary["algorithm"].isin(["GA", "MA"]))
        ].copy()

        data["fitness_mean"] = pd.to_numeric(
            data["fitness_mean"], errors="coerce"
        )

        data = data.dropna(
            subset=["generations", "fitness_mean"]
        )

        for algorithm in ["GA", "MA"]:

            group = data[
                data["algorithm"] == algorithm
            ]

            group = (
                group.groupby("generations")["fitness_mean"]
                .mean()
                .sort_index()
            )

            if not group.empty:

                ax.plot(
                    group.index,
                    group.values,
                    marker="o",
                    linewidth=2,
                    label=algorithm,
                )

        ax.set_title(
            SCENARIO_LABELS[scenario].replace("\n", " ")
        )

        ax.set_xlabel("Generations")
        ax.set_ylabel("Mean Fitness")

        ax.grid(alpha=0.3)
        ax.legend()

    # Hide the unused sixth subplot.
    axes[-1].set_visible(False)

    fig.suptitle(
        "Fitness Convergence Across Scenarios",
        fontsize=15,
        fontweight="bold",
    )

    save_figure(
        fig,
        "02_fitness_convergence_all_scenarios.png",
    )


# ============================================================
# 6. EXECUTION TIME COMPARISON
# ============================================================

def plot_execution_time(summary, runs):

    time_data = build_comparison_table(
        summary,
        runs,
        metric="time_mean_sec",
        source="summary",
    )

    # Baseline is not an optimization algorithm.
    time_data = time_data[["GA", "MA"]]

    fig, ax = plt.subplots(figsize=(11, 6))

    time_data.rename(
        index=SCENARIO_LABELS
    ).plot(
        kind="bar",
        ax=ax,
        width=0.7,
    )

    ax.set_title(
        "Execution Time Comparison Across Scenarios",
        fontsize=14,
        fontweight="bold",
    )

    ax.set_xlabel("Scenario")
    ax.set_ylabel("Mean Execution Time (Seconds)")

    ax.tick_params(axis="x", rotation=0)

    ax.grid(
        axis="y",
        alpha=0.3,
    )

    ax.legend(title="Algorithm")

    save_figure(
        fig,
        "03_execution_time_all_scenarios.png",
    )


# ============================================================
# 7. PEAK DEMAND AND CO2 COMPARISON
# ============================================================

def plot_system_performance(summary, runs):

    peak_data = build_comparison_table(
        summary,
        runs,
        metric="peak_grid",
        source="runs",
    )

    co2_data = build_comparison_table(
        summary,
        runs,
        metric="co2",
        source="runs",
    )

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(16, 6),
    )

    # Peak Demand
    peak_data.rename(
        index=SCENARIO_LABELS
    ).plot(
        kind="bar",
        ax=axes[0],
        width=0.75,
    )

    axes[0].set_title(
        "Peak Grid Demand",
        fontweight="bold",
    )

    axes[0].set_xlabel("Scenario")
    axes[0].set_ylabel("Peak Demand (kW)")

    axes[0].tick_params(axis="x", rotation=0)
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(title="Method")

    # CO2 Emissions
    co2_data.rename(
        index=SCENARIO_LABELS
    ).plot(
        kind="bar",
        ax=axes[1],
        width=0.75,
    )

    axes[1].set_title(
        "CO2 Emissions",
        fontweight="bold",
    )

    axes[1].set_xlabel("Scenario")
    axes[1].set_ylabel("CO2 Emissions (kg)")

    axes[1].tick_params(axis="x", rotation=0)
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].legend(title="Method")

    fig.suptitle(
        "System Performance Comparison",
        fontsize=15,
        fontweight="bold",
    )

    save_figure(
        fig,
        "04_system_performance_all_scenarios.png",
    )


# ============================================================
# 8. MAIN
# ============================================================

def main():

    print("=" * 60)
    print("SMART GRID - COMBINED VISUALIZATION")
    print("=" * 60)

    # Read and validate data before removing old plots.
    summary, runs = read_results()

    validate_data(summary, runs)

    prepare_output_folder()

    print("\nCleaning old visualization files...")

    remove_old_plots()

    print("\nGenerating combined plots...")

    plot_cost_comparison(summary, runs)

    plot_fitness_convergence(summary)

    plot_execution_time(summary, runs)

    plot_system_performance(summary, runs)

    print("\n" + "=" * 60)
    print("VISUALIZATION COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"\nGenerated 4 combined figures in:\n{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
