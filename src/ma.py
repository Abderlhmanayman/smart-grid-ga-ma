import random

from src.local_search import local_search
from src.ga import (
    DEFAULT_PARAMS,
    check_params,
    get_bounds,
    random_population,
    sobol_population,
    tournament,
    crossover,
    mutate,
)
from src.fitness import DEFAULT_SCENARIO, baseline_schedule, evaluate


DEFAULT_MA_PARAMS = {
    **DEFAULT_PARAMS,
    "local_search_fraction": 0.2,
    "local_search_iterations": 10,
}


def initialize_population(bounds, pop_size, rng, init_method="random",
                          seed=None, scenario=None, seed_baseline=True):
    scenario = scenario or DEFAULT_SCENARIO

    if init_method == "sobol":
        population = sobol_population(bounds, pop_size, seed=seed)
    else:
        population = random_population(bounds, pop_size, rng)

    if seed_baseline:
        population[0] = baseline_schedule(scenario)
    return population


def evaluate_population(population, scenario, ref):
    return [evaluate(ind, scenario, ref=ref)["fitness"] for ind in population]


def select_for_local_search(population, scores, fraction):
    ranked = sorted(range(len(population)), key=lambda i: scores[i])
    num_selected = max(1, int(len(population) * fraction))
    return ranked[:num_selected]


def improve_population(population, scores, bounds, scenario, ref, params, rng):
    for i in select_for_local_search(population, scores, params["local_search_fraction"]):
        improved, improved_fitness = local_search(
            population[i], bounds, scenario,
            max_iterations=params["local_search_iterations"],
            ref=ref, rng=rng)
        if improved_fitness < scores[i]:
            population[i] = improved
            scores[i] = improved_fitness
    return population, scores


def run_ma(scenario=None, params=None, seed=None):
    params = {**DEFAULT_MA_PARAMS, **(params or {})}
    check_params(params)

    scenario = scenario or DEFAULT_SCENARIO
    rng = random.Random(seed)

    bounds = get_bounds(scenario["appliances"])
    pop_size = params["population_size"]
    ref = evaluate(baseline_schedule(scenario), scenario)

    population = initialize_population(
        bounds, pop_size, rng, params["init_method"], seed, scenario,
        params["seed_baseline"])
    scores = evaluate_population(population, scenario, ref)

    best_fitness = min(scores)
    best_schedule = population[scores.index(best_fitness)][:]

    history = {"best_fitness": [best_fitness],
               "average_fitness": [sum(scores) / pop_size]}

    for _ in range(params["generations"]):
        # Elitism
        ranked = sorted(zip(scores, population), key=lambda x: x[0])
        next_population = [s[:] for _, s in ranked[:params["elitism"]]]

        # Selection, crossover, mutation
        while len(next_population) < pop_size:
            a = tournament(population, scores, rng, params["tournament_size"])
            b = tournament(population, scores, rng, params["tournament_size"])
            c1, c2 = crossover(a, b, params["crossover_probability"], rng)
            next_population.append(mutate(c1, bounds, params["mutation_probability"], rng))
            if len(next_population) < pop_size:
                next_population.append(mutate(c2, bounds, params["mutation_probability"], rng))

        # Evaluate offspring, then local search
        scores = evaluate_population(next_population, scenario, ref)
        next_population, scores = improve_population(
            next_population, scores, bounds, scenario, ref, params, rng)
        population = next_population

        i = scores.index(min(scores))
        if scores[i] < best_fitness:
            best_fitness = scores[i]
            best_schedule = population[i][:]

        history["best_fitness"].append(best_fitness)
        history["average_fitness"].append(sum(scores) / pop_size)

    return best_schedule, history