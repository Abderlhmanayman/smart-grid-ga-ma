"""
Exhaustive search: try EVERY possible schedule and find the true best one.

The number of possible schedules is small (about 1.4 million, or 7.2 million with
two EVs), so we can check all of them. This proves whether the GA and the MA
really found the best schedule, and it shows how low the peak can ever go.


"""
import csv
import math
import os
import sys
import time
from itertools import product

from src import models
from src.fitness import baseline_schedule, evaluate
from src.ga import get_bounds

TOLERANCE = 1e-9
RESULTS_CSV = "results/results.csv"


def data_key(scenario):
    """Two scenarios with the same key have exactly the same data."""
    appliances = tuple(tuple(sorted(a.items())) for a in scenario["appliances"])
    return (appliances, tuple(scenario["prices"]),
            tuple(scenario["solar_gen"]), tuple(scenario["baseline"]))


def search(scenario):
    """Evaluate every schedule. Returns the facts we care about."""
    ref = evaluate(baseline_schedule(scenario), scenario)
    base = evaluate(baseline_schedule(scenario), scenario, ref=ref)
    bounds = get_bounds(scenario["appliances"])
    total = math.prod(high - low + 1 for low, high in bounds)

    best = {"fitness": float("inf")}
    lowest_peak, count_lowest = float("inf"), 0
    start = time.perf_counter()

    for done, schedule in enumerate(product(*[range(lo, hi + 1) for lo, hi in bounds]), 1):
        r = evaluate(list(schedule), scenario, ref=ref)
        if r["fitness"] < best["fitness"]:
            best = {"fitness": r["fitness"], "schedule": list(schedule),
                    "cost": r["cost"], "peak": r["peak_grid"]}
        peak = round(r["peak_grid"], 6)
        if peak < lowest_peak - TOLERANCE:
            lowest_peak, count_lowest = peak, 1
        elif abs(peak - lowest_peak) < TOLERANCE:
            count_lowest += 1
        if done % 20000 == 0:
            print(f"   searching... {done / total:6.1%}", end="\r", flush=True)

    return {"total": total, "seconds": time.perf_counter() - start, "best": best,
            "lowest_peak": lowest_peak, "count_lowest": count_lowest,
            "baseline": {"fitness": base["fitness"], "cost": base["cost"],
                         "peak": base["peak_grid"]}}


def describe_schedule(scenario, schedule):
    return ", ".join(f'{a["name"]}={s}' for a, s in zip(scenario["appliances"], schedule))


def load_runs():
    """{(scenario, algorithm, generations): [fitness of every seed]} from main.py."""
    runs = {}
    if not os.path.exists(RESULTS_CSV):
        return runs
    with open(RESULTS_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["algorithm"] in ("GA", "MA"):
                key = (row["scenario"], row["algorithm"], int(row["generations"]))
                runs.setdefault(key, []).append(float(row["fitness"]))
    return runs


def hit_rates(name, optimum, runs):
    """One row per (algorithm, generations): how many runs reached the optimum."""
    rows = []
    for (scenario, algorithm, generations), fits in sorted(runs.items()):
        if scenario == name:
            hits = sum(1 for x in fits if abs(x - optimum) < TOLERANCE)
            rows.append({"scenario": name, "algorithm": algorithm,
                         "generations": generations, "runs": len(fits),
                         "reached_optimum": hits})
    return rows


def print_report(name, scenario, result, rates):
    best, base = result["best"], result["baseline"]
    saving = (base["cost"] - best["cost"]) / base["cost"] * 100
    print("=" * 72)
    print(name)
    took = "reused" if result.get("reused") else f"{result['seconds']:.0f} s"
    print(f"  schedules tried      : {result['total']:,}  ({took})")
    print(f"  baseline             : fitness {base['fitness']:.4f}, "
          f"cost {base['cost']:.3f}, peak {base['peak']:.2f} kW")
    print(f"  best possible        : fitness {best['fitness']:.6f}, "
          f"cost {best['cost']:.3f} ({saving:.2f}% cheaper), peak {best['peak']:.2f} kW")
    print(f"  best schedule        : {describe_schedule(scenario, best['schedule'])}")
    print(f"  lowest possible peak : {result['lowest_peak']:.2f} kW "
          f"(reached by {result['count_lowest']:,} schedules)")
    if result["lowest_peak"] >= base["peak"] - TOLERANCE:
        print("                         -> no schedule can lower the peak below the baseline")

    if rates:
        print("\n  runs that reached the best schedule:")
        print("    generations |    GA    |    MA")
        table = {}
        for r in rates:
            table.setdefault(r["generations"], {})[r["algorithm"]] = r
        for generations in sorted(table):
            cells = []
            for algorithm in ("GA", "MA"):
                r = table[generations].get(algorithm)
                cells.append(f"{r['reached_optimum']:>3}/{r['runs']:<3}" if r else "   -   ")
            print(f"    {generations:>11} |  {cells[0]}  |  {cells[1]}")


def save_csv(path, rows):
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print("saved", path)


if __name__ == "__main__":
    names = sys.argv[1:] or list(models.SCENARIOS)
    unknown = [n for n in names if n not in models.SCENARIOS]
    if unknown:
        raise SystemExit(f"Unknown scenario(s): {unknown}\nAvailable: {list(models.SCENARIOS)}")

    runs = load_runs()
    if not runs:
        print("Note: results/results.csv not found, so the hit-rate table is skipped.\n")

    done_by_data = {}          # data_key -> (name, result): never search the same data twice
    summary_rows, rate_rows = [], []

    for name in names:
        scenario = models.get_scenario(name)
        key = data_key(scenario)
        if key in done_by_data:
            first_name, result = done_by_data[key]
            result = dict(result, reused=True)
            print(f"\n{name}: same data as {first_name}, reusing its result.")
        else:
            print(f"\nSearching {name} ...")
            result = search(scenario)
            done_by_data[key] = (name, result)

        rates = hit_rates(name, result["best"]["fitness"], runs)
        print_report(name, scenario, result, rates)
        rate_rows += rates

        summary_rows.append({
            "scenario": name, "schedules_tried": result["total"],
            "baseline_fitness": round(result["baseline"]["fitness"], 6),
            "best_fitness": round(result["best"]["fitness"], 10),
            "baseline_cost": round(result["baseline"]["cost"], 4),
            "best_cost": round(result["best"]["cost"], 4),
            "baseline_peak_kw": round(result["baseline"]["peak"], 3),
            "lowest_peak_kw": round(result["lowest_peak"], 3),
            "schedules_at_lowest_peak": result["count_lowest"],
            "best_schedule": describe_schedule(scenario, result["best"]["schedule"])})

    print("=" * 72)
    os.makedirs("results", exist_ok=True)
    save_csv("results/exhaustive.csv", summary_rows)
    save_csv("results/optimum_hit_rate.csv", rate_rows)