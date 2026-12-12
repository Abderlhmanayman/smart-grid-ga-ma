
import csv
import inspect
import os
import random
import statistics
import sys
import time

from src import fitness, local_search
import src.ga as ga
from src import models
from src.fitness import baseline_schedule, evaluate
from src.ga import run_ga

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


def with_default_rng(fn, rng_position):
    """Call fn(...) and add the global `random` module if no rng was passed."""
    def wrapper(*args):
        if len(args) == rng_position:
            args = args + (random,)
        return fn(*args)
    return wrapper


def load_run_ma():
    """Import src/ma.py without editing it (it expects helpers that ga.py lacks)."""
    names = ("tournament", "crossover", "mutate")
    original = {n: getattr(ga, n) for n in names}
    ga.tournament = with_default_rng(original["tournament"], 2)
    ga.crossover = with_default_rng(original["crossover"], 3)
    ga.mutate = with_default_rng(original["mutate"], 3)
    ga.random_schedule = lambda bounds: [random.randint(lo, hi) for lo, hi in bounds]
    try:
        from src.ma import run_ma
    except ImportError as error:
        print("MA not loaded:", error)
        return None
    finally:  # put the GA module back exactly as it was
        for n in names:
            setattr(ga, n, original[n])
        del ga.random_schedule

    if "appliances" in inspect.signature(run_ma).parameters:  # old interface
        return lambda scenario, params, seed: run_ma(
            scenario["appliances"], params, seed, scenario)
    return run_ma


def run_once(name, fn, scenario_name, scenario, params, seed, ref):
    start = time.perf_counter()
    best_schedule, _history = fn(scenario, params, seed)
    elapsed = time.perf_counter() - start
    r = evaluate(best_schedule, scenario, ref=ref)
    return {"scenario": scenario_name, "algorithm": name,
            "generations": params["generations"], "seed": seed,
            "fitness": r["fitness"], "cost": r["cost"], "peak_grid": r["peak_grid"],
            "co2": r["co2"], "time_sec": round(elapsed, 4)}


def baseline_row(scenario_name, scenario, ref):
    """The reference schedule (the appliances' default start times)."""
    r = evaluate(baseline_schedule(scenario), scenario, ref=ref)
    return {"scenario": scenario_name, "algorithm": "Baseline", "generations": "",
            "seed": "", "fitness": r["fitness"], "cost": r["cost"],
            "peak_grid": r["peak_grid"], "co2": r["co2"], "time_sec": 0}


def improvement_pct(baseline_value, value):
    """How much lower than the baseline, in percent (positive = better)."""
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
    return {"scenario": scenario_name, "algorithm": "Baseline", "generations": "",
            "runs": 1, "fitness_mean": round(base["fitness"], 4), "fitness_std": 0,
            "fitness_best": round(base["fitness"], 4),
            "cost_mean": round(base["cost"], 4), "co2_mean": round(base["co2"], 4),
            "time_mean_sec": 0, "fitness_improvement_pct": 0, "cost_improvement_pct": 0}



def tune(algorithms, scenario_name, scenario, ref):
    """Try every population size x mutation probability."""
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
    algorithms = {"GA": run_ga}
    run_ma = load_run_ma()
    if run_ma is not None:
        algorithms["MA"] = run_ma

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


# scenario = models.get_scenario("solar_summer_optimised")
# starts = fitness.baseline_schedule(scenario)

# peak_model = models.compute_peak_load(
#     starts,
#     appliances=scenario["appliances"],
#     baseline=scenario["baseline"],
#     prices=scenario["prices"],
#     solar_gen=scenario["solar_gen"]
# )

# peak_fitness = fitness.evaluate(starts, scenario)["peak_grid"]

# print("Models Peak:", peak_model)
# print("Fitness Peak:", peak_fitness)
# print("Difference:", abs(peak_model - peak_fitness))


# scenario = models.get_scenario("solar_summer_optimised")

# baseline = fitness.baseline_schedule(scenario)
# ref = fitness.evaluate(baseline, scenario)

# result = fitness.evaluate(baseline, scenario, ref=ref)

# print("Peak Grid:", result["peak_grid"])
# print("Peak Excess:", result["peak_excess_kw"])
# print("Peak Penalty:", result["peak_penalty"])
# print("Fitness:", result["fitness"])


# scenario = models.get_scenario("solar_summer_optimised")

# base_only_peak = max(
#     max(b - s, 0.0)
#     for b, s in zip(
#         scenario["baseline"],
#         scenario["solar_gen"]
#     )
# )

# print("Minimum possible grid peak from base load:", base_only_peak)
# print("Required threshold:", models.PEAK_THRESHOLD_KW)


# scenario = models.get_scenario("solar_summer_optimised")
# bounds = ga.get_bounds(scenario["appliances"])

# schedule = fitness.baseline_schedule(scenario)

# neighbors = local_search.generate_neighbors(
#     schedule,
#     bounds
# )

# print("Original schedule:", schedule)
# print("Number of neighbors:", len(neighbors))
# print("First 5 neighbors:", neighbors[:5])



# from src.ma import run_ma

# scenario = models.get_scenario("solar_summer_optimised")

# params = {
#     "population_size": 50,
#     "generations": 10,
#     "local_search_fraction": 0.2,
#     "local_search_iterations": 10,
# }

# best_schedule, history = run_ma(
#     scenario=scenario,
#     params=params,
#     seed=42,
# )

# print("Best Schedule:", best_schedule)
# print("Best Fitness:", history["best_fitness"][-1])
# print("Total Evaluations:", history["total_evaluations"])
# print("Evaluations per Generation:", history["evaluations"])
# result = fitness.evaluate(
#     best_schedule,
#     scenario,
#     ref=fitness.evaluate(
#         fitness.baseline_schedule(scenario),
# #         scenario
# #     )
# # )

# print("Cost:", result["cost"])
# print("Peak Grid:", result["peak_grid"])
# print("Peak Excess:", result["peak_excess_kw"])
# print("Peak Penalty:", result["peak_penalty"])
# print("Violations:", result["violations"])


# from src.ga import run_ga

# scenario = models.get_scenario("solar_summer_optimised")

# params = {
#     "population_size": 50,
#     "generations": 10,
# }

# best_schedule_ga, history_ga = run_ga(
#     scenario=scenario,
#     params=params,
#     seed=42,
# )

# print("Best Schedule:", best_schedule_ga)
# print("Best Fitness:", history_ga["best_fitness"][-1])
# print("Total Evaluations:", history_ga["total_evaluations"])
# print("Evaluations per Generation:", history_ga["evaluations"])

# scenario = models.get_scenario("solar_summer_optimised")

# ref = fitness.evaluate(
#     fitness.baseline_schedule(scenario),
#     scenario
# )

# ga_result = fitness.evaluate(
#     best_schedule_ga,
#     scenario,
#     ref=ref
# )

# print("GA Cost:", ga_result["cost"])
# print("GA Peak Grid:", ga_result["peak_grid"])
# print("GA Peak Excess:", ga_result["peak_excess_kw"])
# print("GA Peak Penalty:", ga_result["peak_penalty"])
# print("GA Violations:", ga_result["violations"])