
import random
from src.local_search import local_search

from src.ga import (
    DEFAULT_PARAMS,
    get_bounds,
    random_schedule,
    sobol_population,
    tournament,
    crossover,
    mutate
)

from src.fitness import (
    DEFAULT_SCENARIO,
    baseline_schedule,
    evaluate
)


DEFAULT_MA_PARAMS = {
    **DEFAULT_PARAMS,
    "local_search_fraction": 0.2,
    "local_search_iterations": 10
}


def initialize_population(bounds, pop_size, init_method="random", seed=None, scenario=None):
    scenario = scenario or DEFAULT_SCENARIO

    if init_method == "sobol":
        population = sobol_population(bounds, pop_size, seed=seed)
    else:
        population = [
            random_schedule(bounds)
            for _ in range(pop_size)
        ]

    population[0] = baseline_schedule(scenario)

    return population


def evaluate_population(population, scenario, ref):
    scores = []

    for individual in population:
        fitness = evaluate(
            individual,
            scenario,
            ref=ref
        )["fitness"]

        scores.append(fitness)

    return scores


def select_for_local_search(population, scores, fraction):
    ranked_indices = sorted(
        range(len(population)),
        key=lambda i: scores[i]
    )

    num_selected = max(1, int(len(population) * fraction))

    selected_indices = ranked_indices[:num_selected]

    return selected_indices

# use local search
def improve_population(population, scores, bounds, scenario, ref, params):
    selected_indices = select_for_local_search(
        population,
        scores,
        params["local_search_fraction"]
    )

    for i in selected_indices:
        improved_schedule, improved_fitness = local_search(
            population[i],
            bounds,
            scenario,
            max_iterations=params["local_search_iterations"],
            ref=ref
        )

        if improved_fitness < scores[i]:
            population[i] = improved_schedule
            scores[i] = improved_fitness

    return population, scores


def run_ma(appliances, params=None, seed=None, scenario=None):
    params = {**DEFAULT_MA_PARAMS, **(params or {})}
    scenario = scenario or DEFAULT_SCENARIO

    random.seed(seed)

    bounds = get_bounds(appliances)

    ref = evaluate(baseline_schedule(scenario), scenario)

    population = initialize_population(
        bounds,
        params["population_size"],
        params["init_method"],
        seed,
        scenario
    )

    best_schedule = None
    best_fitness = float("inf")

    history = {
        "best_fitness": [],
        "average_fitness": []
    }

    for generation in range(params["generations"]):

        scores = evaluate_population(population, scenario, ref)

        current_best_index = scores.index(min(scores))

        if scores[current_best_index] < best_fitness:
            best_fitness = scores[current_best_index]
            best_schedule = population[current_best_index][:]

        # Elitism
        ranked = sorted(
            zip(scores, population),
            key=lambda x: x[0]
        )

        next_population = [
            schedule[:]
            for _, schedule in ranked[:2]
        ]

        # Selection, Crossover and Mutation
        while len(next_population) < params["population_size"]:

            parent_a = tournament(population, scores)
            parent_b = tournament(population, scores)

            child1, child2 = crossover(
                parent_a,
                parent_b,
                params["crossover_probability"]
            )

            child1 = mutate(
                child1,
                bounds,
                params["mutation_probability"]
            )

            child2 = mutate(
                child2,
                bounds,
                params["mutation_probability"]
            )

            next_population.append(child1)

            if len(next_population) < params["population_size"]:
                next_population.append(child2)

        # Evaluate Offspring
        offspring_scores = evaluate_population(
            next_population,
            scenario,
            ref
        )

        # Local Search
        next_population, offspring_scores = improve_population(
            next_population,
            offspring_scores,
            bounds,
            scenario,
            ref,
            params
        )

        offspring_best_index = offspring_scores.index(min(offspring_scores))
        
        if offspring_scores[offspring_best_index] < best_fitness:
            best_fitness = offspring_scores[offspring_best_index]
            best_schedule = next_population[offspring_best_index][:]

            history["best_fitness"].append(best_fitness)
            history["average_fitness"].append(
                sum(scores) / len(scores)
            )
        
        population = next_population

    return best_schedule, history
