
import random

from src import models
from src.fitness import baseline_schedule, evaluate
from src.ga import get_bounds

N_SAMPLES = 20000
rng = random.Random(0)

for name in models.SCENARIOS:
    scenario = models.get_scenario(name)
    bounds = get_bounds(scenario["appliances"])
    ref = evaluate(baseline_schedule(scenario), scenario)

    lowest = None  # result of the schedule with the lowest peak_grid
    for _ in range(N_SAMPLES):
        schedule = [rng.randint(low, high) for low, high in bounds]
        result = evaluate(schedule, scenario, ref=ref)
        if lowest is None or result["peak_grid"] < lowest["peak_grid"]:
            lowest = result

    print(f"{name}: baseline peak = {ref['peak_grid']:.2f} kW, "
          f"lowest peak found = {lowest['peak_grid']:.2f} kW")
    if lowest["peak_grid"] < ref["peak_grid"] - 1e-9:
        print(f"   the peak CAN be reduced. That schedule: cost = {lowest['cost']:.3f} "
              f"(baseline {ref['cost']:.3f}), fitness = {lowest['fitness']:.4f}")
    else:
        print("   no schedule lowered the peak: it looks fixed by the scenario itself.")