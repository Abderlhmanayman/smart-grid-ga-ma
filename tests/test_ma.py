import unittest

from src.ma import (initialize_population, evaluate_population,
                    improve_population, run_ma, DEFAULT_MA_PARAMS)
from src.ga import get_bounds
from src.fitness import DEFAULT_SCENARIO, baseline_schedule, evaluate
from src.local_search import generate_neighbors
import random


class MemeticTests(unittest.TestCase):
    def setUp(self):
        self.scenario = DEFAULT_SCENARIO
        self.bounds = get_bounds(self.scenario["appliances"])
        self.ref = evaluate(baseline_schedule(self.scenario), self.scenario)
        self.params = {**DEFAULT_MA_PARAMS, "population_size": 5,
                       "local_search_fraction": 0.2, "local_search_iterations": 2}

    def test_neighbors_use_project_shift_range(self):
        neighbors = generate_neighbors([10], [(5, 15)])
        self.assertEqual(
            sorted(candidate[0] for candidate in neighbors),
            [8, 9, 11, 12]
        )

    def test_local_search_never_worsens(self):
        rng = random.Random(42)
        pop = initialize_population(self.bounds, 5, rng, "random", 42, self.scenario)
        fitness_cache = {}
        evaluation_counter = [0]
        before = evaluate_population(
            pop, self.scenario, self.ref, fitness_cache, evaluation_counter
        )
        pop, after = improve_population(
            pop, before[:], self.bounds, self.scenario,
            self.ref, self.params, rng, fitness_cache, evaluation_counter
        )
        self.assertLessEqual(min(after), min(before))

    def test_run_ma_beats_or_matches_baseline(self):
        params = {**self.params, "generations": 5}
        best, history = run_ma(self.scenario, params, 0)
        r = evaluate(best, self.scenario, ref=self.ref)
        self.assertEqual(r["violations"], 0)
        self.assertLessEqual(r["fitness"], 1.0)
        self.assertEqual(len(history["best_fitness"]), 6)  # initial + 5 generations

    def test_same_seed_same_result(self):
        params = {**self.params, "generations": 5}
        self.assertEqual(run_ma(self.scenario, params, 7)[0],
                         run_ma(self.scenario, params, 7)[0])


if __name__ == "__main__":
    unittest.main()