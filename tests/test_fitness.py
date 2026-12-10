import unittest

from src import models
from src.fitness import evaluate, baseline_schedule
from data.data import WINDOW_PENALTY, GRID_CO2_KG_PER_KWH, W_COST, W_PEAK


class FitnessTests(unittest.TestCase):
   def test_plan_examples(self):
      sc = dict(prices=[1]*6 + [2]*10 + [5]*6 + [2]*2,
                  solar_gen=[0]*11 + [3]*5 + [0]*8, baseline=[0]*24,
                  appliances=[dict(name=name, power_kw=p, duration_slots=d,
                                 earliest_start=0, latest_end=e, interruptible=False)
                              for name, p, d, e in
                              [("washer", 2, 1, 23), ("EV", 3, 2, 24), ("heater", 2, 1, 24)]])
      for starts, expected in [([18, 18, 19], (50, 5, 5)), ([2, 12, 3], (4, 3, 2)),
                                 ([2, 10, 19], (18, 3, 3)), ([2, 10, 4], (10, 3, 3))]:
            r = evaluate(starts, sc)
            self.assertEqual((r["cost"], r["peak"], r["peak_grid"]), expected)

      # normalized fitness, relative to the first case
      ref = evaluate([18, 18, 19], sc)
      for starts, expected in [([18, 18, 19], 1.0),
                                 ([2, 12, 3], 0.24),    # 0.5*4/50  + 0.5*2/5
                                 ([2, 10, 19], 0.48),   # 0.5*18/50 + 0.5*3/5
                                 ([2, 10, 4], 0.40)]:   # 0.5*10/50 + 0.5*3/5
            self.assertAlmostEqual(evaluate(starts, sc, ref)["fitness"], expected)
      self.assertAlmostEqual(evaluate([2, 12, 3], sc)["co2"], 4 * GRID_CO2_KG_PER_KWH)

   def test_interruptible_ev(self):
      prices = [0.0] * 24
      prices[19:] = [.50, .40, .10, .30, .05]
      # EV Charger is interruptible (index 4); Washing Machine is not.
      sc = dict(appliances=[models.APPLIANCES[4]], prices=prices,
                  baseline=[0] * 24, solar_gen=[0] * 24)
      r = evaluate([18], sc)
      self.assertEqual([h for h, kw in enumerate(r["load_kw"]) if kw], [18, 20, 21, 22])

   def test_team_scenarios(self):
      for name in models.SCENARIOS:
            with self.subTest(name=name):
               sc = models.get_scenario(name)
               starts = baseline_schedule(sc)
               r = evaluate(starts, sc)
               args = {k: sc[k] for k in ("appliances", "prices", "solar_gen", "baseline")}
               self.assertEqual(round(r["cost"], 4), models.compute_energy_cost(starts, **args))
               self.assertEqual(r["peak"], models.compute_peak_load(starts, **args))
               self.assertEqual(r["violations"], 0)

   def test_windows(self):
      starts = baseline_schedule()
      starts[:2] = [7, 23]
      r = evaluate(starts)
      self.assertEqual(r["violations"], 2)
      r2 = evaluate(starts, ref=r)
      self.assertAlmostEqual(
            r2["fitness"],
            W_COST + W_PEAK + 2 * WINDOW_PENALTY + r2["peak_penalty"]
      )

   def test_invalid_input(self):
      with self.assertRaises(ValueError):
            evaluate([9])


if __name__ == "__main__":
   unittest.main()