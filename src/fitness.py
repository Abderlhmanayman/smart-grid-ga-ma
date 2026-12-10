from src import models
from data.data import (WINDOW_PENALTY, GRID_CO2_KG_PER_KWH, W_COST, W_PEAK , PEAK_PENALTY)
DEFAULT_SCENARIO = models.get_scenario("solar_summer_optimised")

# DEFAULT_START = {
#     "Washing Machine": 9, "EV Charger": 20, "HVAC System": 7,
#     "Dishwasher": 8, "Water Heater": 6, "Cloth Dryer": 10,
#     "Pool Pump": 10, "EV Charger 2 (Second Car)": 17,
# }

def baseline_schedule(scenario=DEFAULT_SCENARIO):
    """Reference first operating hours, in scenario order."""
    return [a["default_start"] for a in scenario["appliances"]]

def evaluate(schedule, scenario=DEFAULT_SCENARIO, ref=None):
    appliances = scenario["appliances"]
    prices = scenario["prices"]
    solar = scenario["solar_gen"]
    base = scenario["baseline"]
    hours = models.NUM_SLOTS
    
    if any(len(values) != hours for values in (prices, solar, base)):
        raise ValueError("Expected 24 hourly prices, solar values and base loads.")

    violations = len(models.validate_schedule(schedule, appliances))
    scheduled = [0.0] * hours

    for start, device in zip(schedule, appliances):
        end = start + device["duration_slots"]
        if (start < device["earliest_start"] or end > device["latest_end"] or device["duration_slots"] == 1):
            # A one-hour cycle has no remaining slots to select.
            active = range(start, min(end, hours))
        else:
            mask = models.build_appliance_schedule(start, device, scheduled,
                                                    prices, solar, base)
            active = [hour for hour, running in enumerate(mask) if running]
        for hour in active:
            scheduled[hour] += device["power_kw"]

    load = [b + s for b, s in zip(base, scheduled)]
    grid = [max(0.0, demand - sun) for demand, sun in zip(load, solar)]
    cost = sum(p * kw for p, kw in zip(prices, grid))
    peak_load = max(load)
    peak_grid = max(grid)
    peak_excess = max(
        0.0,
        peak_grid - models.PEAK_THRESHOLD_KW
    )

    peak_penalty = (
        PEAK_PENALTY
        * peak_excess
        / max(models.PEAK_THRESHOLD_KW, 1e-9)
    )

    energy = sum(grid)  # one hour per slot
    result = dict(
        cost=cost,
        peak=peak_load,
        peak_grid=peak_grid,
        violations=violations,
        peak_excess_kw=peak_excess,
        peak_penalty=peak_penalty,
        co2=energy * GRID_CO2_KG_PER_KWH,
        grid_kwh=energy,
        load_kw=load,
        grid_kw=grid,
        grid_peak_excess_kw=peak_excess
    )
    if ref is not None:
        result["fitness"] = (
            W_COST * cost / max(ref["cost"], 1e-9)
            + W_PEAK * peak_grid / max(ref["peak_grid"], 1e-9)
            + WINDOW_PENALTY * violations
            + peak_penalty
        )
    # fitness is only computed when a reference (the baseline result) is passed    
    return result

if __name__ == "__main__":
    for name in models.SCENARIOS:
        scenario = models.get_scenario(name)
        starts = baseline_schedule(scenario)
        r = evaluate(starts, scenario)
        print(f"{name} baseline {starts}: Cost={r['cost']:.4f}  Peak={r['peak']:.2f} kW  "
            f"PeakGrid={r['peak_grid']:.2f} kW  CO2={r['co2']:.4f} kg  Violations={r['violations']}")

