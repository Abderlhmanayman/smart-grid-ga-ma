"""
Sample output for section 4.7: best schedule and load profile (summer scenario).
Run from the project root:  python -m extra.sample_output
"""
from pathlib import Path

import matplotlib.pyplot as plt

import main
from src import models
from src.fitness import baseline_schedule, evaluate

NAME = "solar_summer_optimised"
SEED = 0
GENERATIONS = 100

scenario = models.get_scenario(NAME)
ref = evaluate(baseline_schedule(scenario), scenario)
params = {**main.PARAMS, "generations": GENERATIONS}

schedules = {"Baseline": baseline_schedule(scenario)}
schedules["GA"], _ = main.run_ga(scenario, params, SEED)
schedules["MA"], _ = main.load_run_ma()(scenario, params, SEED)

# Table: start hour of every appliance
print(f"{'Appliance':<20}{'Baseline':>10}{'GA':>6}{'MA':>6}")
for i, a in enumerate(scenario["appliances"]):
    print(f"{a['name']:<20}{schedules['Baseline'][i]:>10}"
          f"{schedules['GA'][i]:>6}{schedules['MA'][i]:>6}")

# Results of each schedule
print()
results = {}
for label, s in schedules.items():
    r = evaluate(s, scenario, ref=ref)
    results[label] = r
    print(f"{label:<9} cost={r['cost']:.4f}  peak_grid={r['peak_grid']:.2f} kW  "
          f"CO2={r['co2']:.4f}  fitness={r['fitness']:.4f}")

# Load profile plot
hours = list(range(24))
fig, ax = plt.subplots(figsize=(11, 5.5))
for label, style in [("Baseline", "--"), ("GA", "-"), ("MA", "-")]:
    ax.step(hours, results[label]["grid_kw"], where="post",
            linestyle=style, linewidth=2, label=f"{label} (grid load)")
ax.fill_between(hours, scenario["solar_gen"], step="post", alpha=0.15,
                color="orange", label="Solar generation")
ax.axhline(9.0, color="red", linestyle=":", label="9 kW threshold")
ax.set_xlabel("Hour of the day")
ax.set_ylabel("Power (kW)")
ax.set_title("Grid load profile before and after optimisation (solar summer)")
ax.set_xticks(range(0, 24, 2))
ax.grid(alpha=0.3)
ax.legend()
out = Path("report/plots/07_load_profile_summer.png")
fig.tight_layout()
fig.savefig(out, dpi=200, bbox_inches="tight")
print("\nsaved", out)