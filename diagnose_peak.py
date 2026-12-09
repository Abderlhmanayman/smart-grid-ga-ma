"""
Why does the peak never go down?
For every scenario, compare the baseline schedule with the best GA schedule,
hour by hour, and compute the lowest peak that any schedule could reach.

Run from the project root:  python diagnose_peak.py
"""
from src import models
from src.fitness import baseline_schedule, evaluate
from src.ga import run_ga

PARAMS = {"population_size": 50, "generations": 100,
          "crossover_probability": 0.8, "mutation_probability": 0.1}


def active_appliances(schedule, scenario, hour):
    """Appliances whose [start, start + duration) window covers this hour."""
    names = []
    for start, device in zip(schedule, scenario["appliances"]):
        if start <= hour < start + device["duration_slots"]:
            names.append(f'{device["name"]} ({device["power_kw"]} kW)')
    return names


def diagnose(name):
    scenario = models.get_scenario(name)
    ref = evaluate(baseline_schedule(scenario), scenario)

    baseline = baseline_schedule(scenario)
    best, _history = run_ga(scenario, PARAMS, 0)
    base_result = evaluate(baseline, scenario, ref=ref)
    best_result = evaluate(best, scenario, ref=ref)

    base_load = scenario["baseline"]
    solar = scenario["solar_gen"]
    # Even with every appliance switched off, the grid must supply this much.
    floor = max(max(0.0, b - s) for b, s in zip(base_load, solar))

    print("=" * 70)
    print(name)
    print(f"peak_grid: baseline = {base_result['peak_grid']:.2f} kW, "
          f"best = {best_result['peak_grid']:.2f} kW")
    print(f"lowest possible peak (house base load only): {floor:.2f} kW")
    print()
    print("hour | base_kw | solar_kw | grid_baseline | grid_best")
    for h in range(24):
        mark = "  <-- peak" if abs(best_result["grid_kw"][h] - best_result["peak_grid"]) < 1e-9 else ""
        print(f"{h:4d} | {base_load[h]:7.2f} | {solar[h]:8.2f} | "
              f"{base_result['grid_kw'][h]:13.2f} | {best_result['grid_kw'][h]:9.2f}{mark}")

    peak_hours = [h for h in range(24)
                  if abs(best_result["grid_kw"][h] - best_result["peak_grid"]) < 1e-9]
    print()
    print(f"{len(peak_hours)} hour(s) are at the peak; details for the first 3:")
    for h in peak_hours[:3]:
        print(f"hour {h}: base load = {base_load[h]:.2f} kW, solar = {solar[h]:.2f} kW")
        print("   running in the best schedule:", active_appliances(best, scenario, h) or "none")
        print("   running in the baseline     :", active_appliances(baseline, scenario, h) or "none")

    if abs(best_result["peak_grid"] - floor) < 1e-9:
        print("\nRESULT: the peak equals the lowest possible value. Scheduling cannot reduce it.")
    else:
        print("\nRESULT: the peak is above the lowest possible value, so it could still be reduced.")


if __name__ == "__main__":
    for scenario_name in models.SCENARIOS:
        diagnose(scenario_name)