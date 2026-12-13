
import csv
# import inspect
import os
import random
import statistics
import sys
import time

from src import fitness, local_search
# import src.ga as ga
from src import models
from src.fitness import baseline_schedule, evaluate
from src.ga import run_ga

from src.ma import run_ma
QUICK = "quick" in sys.argv
TUNE = "tune" in sys.argv

N_SEEDS = 3 if QUICK else 30
GENERATION_BUDGETS = [5, 10] if QUICK else [10, 20, 50, 100]
TUNING_SEEDS = 2 if QUICK else 10
TUNING_GENERATIONS = 5 if QUICK else 50
POPULATION_SIZES = [30, 50, 100]
MUTATION_PROBS = [0.05, 0.1, 0.2]

PARAMS = {
    "population_size": 50,
    "crossover_probability": 0.8,
    "mutation_probability": 0.1,
}

SCENARIOS = {name: models.get_scenario(name) for name in models.SCENARIOS}





# def load_run_ma():
#     """Import src/ma.py without editing it (it expects helpers that ga.py lacks)."""
#     names = ("tournament", "crossover", "mutate")
#     original = {n: getattr(ga, n) for n in names}
    # ga.tournament = with_default_rng(original["tournament"], 2)
    # ga.crossover = with_default_rng(original["crossover"], 3)
    # ga.mutate = with_default_rng(original["mutate"], 3)
    # ga.random_schedule = lambda bounds: [random.randint(lo, hi) for lo, hi in bounds]
    # try:
    #     from src.ma import run_ma
    # except ImportError as error:
    #     print("MA not loaded:", error)
    #     return None
    # finally:  # put the GA module back exactly as it was
    #     for n in names:
    #         setattr(ga, n, original[n])
    #     del ga.random_schedule

    # if "appliances" in inspect.signature(run_ma).parameters:  # old interface
    #     return lambda scenario, params, seed: run_ma(
    #         scenario["appliances"], params, seed, scenario)
    # return run_ma


def run_once(name, fn, scenario_name, scenario, params, seed, ref):
    start = time.perf_counter()
    best_schedule, history = fn(scenario, params, seed)
    elapsed = time.perf_counter() - start
    r = evaluate(best_schedule, scenario, ref=ref)
    return {"scenario": scenario_name, "algorithm": name,
            "generations": params["generations"], "seed": seed,
            "fitness": r["fitness"], "cost": r["cost"], "peak_grid": r["peak_grid"],
            "co2": r["co2"], "time_sec": round(elapsed, 4),
            "evaluations": history["total_evaluations"]}


def baseline_row(scenario_name, scenario, ref):
    r = evaluate(baseline_schedule(scenario), scenario, ref=ref)
    return {"scenario": scenario_name, "algorithm": "Baseline", "generations": "",
            "seed": "", "fitness": r["fitness"], "cost": r["cost"],
            "peak_grid": r["peak_grid"], "co2": r["co2"], "time_sec": 0,
            "evaluations": ""}


def improvement_pct(baseline_value, value):
    
    return round((baseline_value - value) / baseline_value * 100, 2)


def summarize(rows, scenario_name, name, generations, base):
    mine = [r for r in rows if r["scenario"] == scenario_name
            and r["algorithm"] == name and r["generations"] == generations]
    fits = [r["fitness"] for r in mine]
    peak_mean = statistics.mean(r["peak_grid"] for r in mine)
    fit_mean = statistics.mean(fits)
    cost_mean = statistics.mean(r["cost"] for r in mine)

    return {"scenario": scenario_name, "algorithm": name, "generations": generations,
            "runs": len(mine),
            "fitness_mean": round(fit_mean, 4),
            "fitness_std": round(statistics.stdev(fits), 4),
            "fitness_best": round(min(fits), 4),
            "peak_grid_mean": round(peak_mean, 4),
            "peak_grid_std": round(statistics.stdev(r["peak_grid"] for r in mine), 4),
            "cost_mean": round(cost_mean, 4),
            "co2_mean": round(statistics.mean(r["co2"] for r in mine), 4),
            "time_mean_sec": round(statistics.mean(r["time_sec"] for r in mine), 4),
            "fitness_improvement_pct": improvement_pct(base["fitness"], fit_mean),
            "cost_improvement_pct": improvement_pct(base["cost"], cost_mean)}


def baseline_summary(scenario_name, base):

    return {
        "scenario": scenario_name,
        "algorithm": "Baseline",
        "generations": "",
        "runs": 1,
        "fitness_mean": round(base["fitness"], 4),
        "fitness_std": 0,
        "fitness_best": round(base["fitness"], 4),
        "peak_grid_mean": round(base["peak_grid"], 4),
        "peak_grid_std": 0,
        "cost_mean": round(base["cost"], 4),
        "co2_mean": round(base["co2"], 4),
        "time_mean_sec": 0,
        "fitness_improvement_pct": 0,
        "cost_improvement_pct": 0
    }

    return {"scenario": scenario_name, "algorithm": "Baseline", "generations": "",
            "runs": 1, "fitness_mean": round(base["fitness"], 4), "fitness_std": 0,
            "fitness_best": round(base["fitness"], 4),
            "peak_grid_mean": round(base["peak_grid"], 4), "peak_grid_std": 0,
            "cost_mean": round(base["cost"], 4), "co2_mean": round(base["co2"], 4),
            "time_mean_sec": 0, "fitness_improvement_pct": 0, "cost_improvement_pct": 0}




def tune(algorithms, scenario_name, scenario, ref):
    
    rows = []

    for name, fn in algorithms.items():
        for pop in POPULATION_SIZES:
            for mut in MUTATION_PROBS:
                params = {
                    **PARAMS,
                    "population_size": pop,
                    "mutation_probability": mut,
                    "generations": TUNING_GENERATIONS
                }

                results = [
                    run_once(name, fn, scenario_name, scenario, params, seed, ref)
                    for seed in range(TUNING_SEEDS)
                ]

                fits = [r["fitness"] for r in results]
                peaks = [r["peak_grid"] for r in results]

                rows.append({
                    "scenario": scenario_name,
                    "algorithm": name,
                    "population_size": pop,
                    "mutation_probability": mut,

                    "fitness_mean": round(statistics.mean(fits), 4),
                    "fitness_std": round(statistics.stdev(fits), 4),
                    "fitness_best": round(min(fits), 4),

                    "peak_grid_mean": round(statistics.mean(peaks), 4),
                    "peak_grid_std": round(statistics.stdev(peaks), 4),
                    "peak_grid_best": round(min(peaks), 4)
                })

        print(f"[{scenario_name}] tuning {name} done")

    return rows


def save_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", path)


if __name__ == "__main__":
    algorithms = {
    "GA": run_ga,
    "MA": run_ma
}

    rows, summary, tuning_rows = [], [], []
    for scenario_name, scenario in SCENARIOS.items():
        ref = evaluate(baseline_schedule(scenario), scenario)
        base = baseline_row(scenario_name, scenario, ref)
        rows.append(base)

        for generations in GENERATION_BUDGETS:
            params = {**PARAMS, "generations": generations}
            for name, fn in algorithms.items():
                rows += [run_once(name, fn, scenario_name, scenario, params, seed, ref)
                        for seed in range(N_SEEDS)]
                print(f"[{scenario_name}] {name}, {generations} generations: done")

        summary.append(baseline_summary(scenario_name, base))
        summary += [summarize(rows, scenario_name, name, generations, base)
                    for generations in GENERATION_BUDGETS for name in algorithms]

        if TUNE:
            tuning_rows += tune(algorithms, scenario_name, scenario, ref)

    os.makedirs("results", exist_ok=True)
    save_csv("results/results.csv", rows)
    save_csv("results/summary.csv", summary)
    if tuning_rows:
        save_csv("results/tuning.csv", tuning_rows)

