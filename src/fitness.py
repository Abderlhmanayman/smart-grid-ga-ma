import unittest
from src import models
from data.data import (WINDOW_PENALTY, GRID_CO2_KG_PER_KWH, W_COST, W_PEAK)
DEFAULT_SCENARIO = models.get_scenario("solar_summer_optimised")

DEFAULT_START = {
    "Washing Machine": 9, "EV Charger": 20, "HVAC System": 7,
    "Dishwasher": 8, "Water Heater": 6, "Cloth Dryer": 10,
    "Pool Pump": 10, "EV Charger 2 (Second Car)": 17,
}

def baseline_schedule(scenario=DEFAULT_SCENARIO):
    """Reference first operating hours, in scenario order."""
    return [DEFAULT_START[" ".join(a["name"].split())] for a in scenario["appliances"]]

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
    energy = sum(grid)  # one hour per slot
    result = dict(cost=cost, peak=peak_load, peak_grid=peak_grid,
                violations=violations,
                co2=energy * GRID_CO2_KG_PER_KWH, grid_kwh=energy,
                load_kw=load, grid_kw=grid,
                grid_peak_excess_kw=max(0.0, peak_grid - models.PEAK_THRESHOLD_KW))
    if ref is not None:
        # Normalize fitness to reference values, so that different scenarios can be compared.
        result["fitness"] = (W_COST * cost / max(ref["cost"], 1e-9)
                             + W_PEAK * peak_grid / max(ref["peak_grid"], 1e-9)
                             + WINDOW_PENALTY * violations)
    # else, return raw values for fitness calculation in GA.
    return result


class FitnessTests(unittest.TestCase):
    def test_plan_examples(self):
        sc = dict(prices=[1]*6 + [2]*10 + [5]*6 + [2]*2,
                solar_gen=[0]*11 + [3]*5 + [0]*8, baseline=[0]*24,
                appliances=[dict(name=name, power_kw=p, duration_slots=d,
                                earliest_start=0, latest_end=e, interruptible=False)
                            for name, p, d, e in
                            [("washer", 2, 1, 23), ("EV", 3, 2, 24), ("heater", 2, 1, 24)]])
        for starts, expected in [([18,18,19], (50,5,5)), ([2,12,3], (4,3,2)),
                                    ([2,10,19], (18,3,3)), ([2,10,4], (10,3,3))]:
            r = evaluate(starts, sc)
            self.assertEqual((r["cost"], r["peak"], r["peak_grid"]), expected)

        # normalized fitness, relative to the first case
        ref = evaluate([18, 18, 19], sc)
        for starts, expected in [([18,18,19], 1.0),
                                    ([2,12,3], 0.24),    # 0.5*4/50  + 0.5*2/5
                                    ([2,10,19], 0.48),   # 0.5*18/50 + 0.5*3/5
                                    ([2,10,4], 0.40)]:   # 0.5*10/50 + 0.5*3/5
            self.assertAlmostEqual(evaluate(starts, sc, ref)["fitness"], expected)
        self.assertAlmostEqual(evaluate([2,12,3], sc)["co2"], 4 * GRID_CO2_KG_PER_KWH)

    def test_interruptible_ev(self):
        prices = [0.0]*24
        prices[19:] = [.50,.40,.10,.30,.05]
        sc = dict(appliances=[models.APPLIANCES[1]], prices=prices,
                baseline=[0]*24, solar_gen=[0]*24)
        r = evaluate([18], sc)
        self.assertEqual([h for h, kw in enumerate(r["load_kw"]) if kw], [18,21,22,23])

    def test_team_scenarios(self):
        for name in models.SCENARIOS:
            with self.subTest(name=name):
                sc = models.get_scenario(name)
                starts = baseline_schedule(sc)
                r = evaluate(starts, sc)
                args = {k: sc[k] for k in ("appliances","prices","solar_gen","baseline")}
                self.assertEqual(round(r["cost"], 4), models.compute_energy_cost(starts, **args))
                self.assertEqual(r["peak"], models.compute_peak_load(starts, **args))
                self.assertEqual(r["violations"], 0)

    def test_windows(self):
        starts = baseline_schedule()
        starts[:2] = [7, 23]
        r = evaluate(starts)
        self.assertEqual(r["violations"], 2)
        r2 = evaluate(starts, ref=r)
        self.assertAlmostEqual(r2["fitness"], W_COST + W_PEAK + 2 * WINDOW_PENALTY)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            evaluate([9])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FitnessTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    for name in models.SCENARIOS:
        scenario = models.get_scenario(name)
        starts = baseline_schedule(scenario)
        r = evaluate(starts, scenario)
        print(f"{name} baseline {starts}: Cost={r['cost']:.4f}  Peak={r['peak']:.2f} kW  "
            f"PeakGrid={r['peak_grid']:.2f} kW  CO2={r['co2']:.4f} kg  Violations={r['violations']}")