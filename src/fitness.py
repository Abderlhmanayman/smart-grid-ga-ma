import unittest
from numbers import Integral

import data.data as data
from src import models  # Updated: scenarios and shared helpers live in src/models.py.

DEFAULT_SCENARIO = models.get_scenario("solar_summer_optimised")
GRID_CO2_KG_PER_KWH = 0.19323
PEAK_WEIGHT = 2
WINDOW_PENALTY = 100

# Task 1 demonstration times, adopted as a reference (not observed usage).

DEFAULT_START = {
    "Washing Machine": 9, "EV Charger": 20, "HVAC System": 7,
    "Dishwasher": 8, "Water Heater": 6, "Cloth Dryer": 10, "Pool Pump": 10,
    "EV Charger 2  (Second Car)": 17,
}


def baseline_schedule(scenario=DEFAULT_SCENARIO):
    """Return one unoptimised start time per appliance in scenario order."""
    return [DEFAULT_START[a["name"]] for a in scenario["appliances"]]


def evaluate(schedule, scenario=DEFAULT_SCENARIO):
    """Score a single day, with one consecutive run per appliance.

    An early start and a missed deadline each count as one broken rule.
    A run extending beyond midnight breaks the deadline only once. Profiles
    and bills cover only hours inside the study day, even for infeasible runs.
    Missing genes or invalid slot indices are input errors.
    """
    appliances = scenario["appliances"]
    if len(schedule) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")
    for start in schedule:
        if isinstance(start, bool) or not isinstance(start, Integral):
            raise ValueError("Each start time must be an integer hour.")
        if not 0 <= int(start) < data.NUM_SLOTS:
            raise ValueError("Start hours must be between 0 and 23.")
    for key in ("prices", "solar_gen", "baseline"):
        if len(scenario[key]) != data.NUM_SLOTS:
            raise ValueError(f"{key} must contain 24 hourly values.")

    violations = 0
    for start, appliance in zip(schedule, appliances):
        end = int(start) + appliance["duration_slots"]
        if start < appliance["earliest_start"]:
            violations += 1
        if end > appliance["latest_end"]:
            violations += 1

    scheduled_kw = models.compute_load_profile(schedule, appliances)
    load_kw = [b + s for b, s in zip(scenario["baseline"], scheduled_kw)]
    grid_kw = [max(0.0, load - solar)
            for load, solar in zip(load_kw, scenario["solar_gen"])]
    # Each slot lasts exactly one hour, so the hourly kW values sum to kWh.
    grid_kwh = sum(grid_kw)
    cost = sum(power * price for power, price in zip(grid_kw, scenario["prices"]))
    peak = max(load_kw)
    fitness = cost + PEAK_WEIGHT * peak + WINDOW_PENALTY * violations
    return {
        "cost": cost, "peak": peak, "violations": violations,
        "co2": grid_kwh * GRID_CO2_KG_PER_KWH, "fitness": fitness,
        "grid_kwh": grid_kwh, "load_kw": load_kw, "grid_kw": grid_kw,
        # Task 1's 8 kW threshold is reported separately from plan fitness.
        "grid_peak_excess_kw": max(0.0, max(grid_kw) - data.PEAK_THRESHOLD_KW),
    }


class FitnessTests(unittest.TestCase):
    def setUp(self):
        # The three-appliance worked example has its own prices and no base load.
        self.example = {
            "appliances": [
                {"power_kw": p, "duration_slots": d, "earliest_start": 0,
                "latest_end": deadline}
                for p, d, deadline in [(2, 1, 23), (3, 2, 24), (2, 1, 24)]
            ],
            "prices": [1]*6 + [2]*10 + [5]*6 + [2]*2,
            "solar_gen": [0]*11 + [3]*5 + [0]*8,
            "baseline": [0]*24,
        }

    def test_plan_examples(self):
        for starts, cost, peak, fitness in [
            ([18, 18, 19], 50, 5, 60), ([2, 12, 3], 4, 3, 10),
            ([2, 10, 19], 18, 3, 24), ([2, 10, 4], 10, 3, 16),
        ]:
            with self.subTest(starts=starts):
                r = evaluate(starts, self.example)
                self.assertEqual((r["cost"], r["peak"], r["violations"],
                                r["fitness"]), (cost, peak, 0, fitness))

    def test_deadline_and_early_start(self):
        self.example["appliances"][2]["earliest_start"] = 5
        r = evaluate([23, 23, 3], self.example)
        self.assertEqual(r["violations"], 3)
        self.assertEqual(r["fitness"], r["cost"] + 2*r["peak"] + 300)

    def test_solar_and_emissions(self):
        r = evaluate([2, 12, 3], self.example)
        self.assertEqual(r["grid_kwh"], 4)
        self.assertAlmostEqual(r["co2"], 4 * GRID_CO2_KG_PER_KWH)
        self.assertEqual(r["grid_kw"][11:16], [0]*5)
        self.assertEqual(r["load_kw"][12], 3)

    def test_bad_inputs(self):
        for starts in ([2, 12], [2, 12, 3, 0], [-1, 12, 3], [2, 24, 3], [2.5, 12, 3]):
            with self.subTest(starts=starts), self.assertRaises(ValueError):
                evaluate(starts, self.example)

    def test_team_scenarios(self):
        for name in models.SCENARIOS:
            with self.subTest(scenario=name):
                sc = models.get_scenario(name)
                starts = baseline_schedule(sc)
                r = evaluate(starts, sc)
                self.assertEqual(r["violations"], 0)
                self.assertEqual(models.validate_schedule(starts, sc["appliances"]), [])
                expected = models.compute_energy_cost(starts, sc["appliances"],
                                                    sc["prices"], sc["solar_gen"],
                                                    sc["baseline"])
                self.assertEqual(round(r["cost"], 4), expected)
                self.assertEqual(r["peak"], models.compute_peak_load(
                    starts, sc["appliances"], sc["baseline"]))


if __name__ == "__main__":
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(FitnessTests)
    if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
        raise SystemExit(1)
    print("\nBaseline schedules (before optimisation)")
    for name in models.SCENARIOS:
        scenario = models.get_scenario(name)
        starts = baseline_schedule(scenario)
        r = evaluate(starts, scenario)
        print(f"{name}: {starts}\n  Cost={r['cost']:.4f}  Peak={r['peak']:.2f} kW"
            f"  CO2={r['co2']:.4f} kg  Violations={r['violations']}"
            f"  Fitness={r['fitness']:.4f}")


