
from src.ma import (
    initialize_population,
    evaluate_population,
    improve_population,
    DEFAULT_MA_PARAMS
)

from src.ga import get_bounds
from src.fitness import DEFAULT_SCENARIO, baseline_schedule, evaluate
from data.data import APPLIANCES


# Settings
params = {
    **DEFAULT_MA_PARAMS,
    "population_size": 5,
    "local_search_fraction": 0.2,
    "local_search_iterations": 2
}

scenario = DEFAULT_SCENARIO
bounds = get_bounds(APPLIANCES)

ref = evaluate(baseline_schedule(scenario), scenario)

# Create Population
population = initialize_population(
    bounds,
    params["population_size"],
    params["init_method"],
    seed=42,
    scenario=scenario
)

# Evaluate before Local Search
scores_before = evaluate_population(population, scenario, ref)

print("Best Fitness Before Local Search:", min(scores_before))

# Apply Local Search
population, scores_after = improve_population(
    population,
    scores_before[:],
    bounds,
    scenario,
    ref,
    params
)

print("Best Fitness After Local Search:", min(scores_after))
