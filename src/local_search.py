
import random

from src.fitness import evaluate, baseline_schedule, DEFAULT_SCENARIO


def generate_neighbors(schedule, bounds):
    """
    Generate all valid neighbors by moving one appliance
    start time one hour earlier or later.
    """
    possible_neighbors = []

    for i in range(len(schedule)):
        low, high = bounds[i]

        for direction in [-1, 1]:
            new_start = schedule[i] + direction

            if low <= new_start <= high:
                neighbor = schedule[:]
                neighbor[i] = new_start
                possible_neighbors.append(neighbor)

    return possible_neighbors


def local_search(
    schedule,
    bounds,
    scenario=None,
    max_iterations=50,
    ref=None,
    rng=random,
    fitness_cache=None,
    evaluation_counter=None):

    scenario = scenario or DEFAULT_SCENARIO

    if ref is None:
        ref = evaluate(baseline_schedule(scenario), scenario)

    if fitness_cache is None:
        fitness_cache = {}

    def fitness_of(candidate):
        key = tuple(candidate)

        if key not in fitness_cache:
            fitness_cache[key] = evaluate(
                candidate, scenario, ref=ref
            )["fitness"]

            if evaluation_counter is not None:
                evaluation_counter[0] += 1

        return fitness_cache[key]

    current_schedule = schedule[:]
    current_fitness = fitness_of(current_schedule)

    for _ in range(max_iterations):

        neighbors = generate_neighbors(
            current_schedule, bounds
        )

        if not neighbors:
            break

        best_neighbor = None
        best_neighbor_fitness = current_fitness

        for neighbor in neighbors:
            fitness = fitness_of(neighbor)

            if fitness < best_neighbor_fitness:
                best_neighbor_fitness = fitness
                best_neighbor = neighbor[:]

        if best_neighbor is None:
            break

        current_schedule = best_neighbor
        current_fitness = best_neighbor_fitness

    return current_schedule, current_fitness


if __name__ == "__main__":

    from src.ga import run_ga, get_bounds

    scenario = DEFAULT_SCENARIO
    bounds = get_bounds(scenario["appliances"])

    ga_schedule, history = run_ga(
        scenario, None, 42
    )

    improved_schedule, improved_fitness = local_search(
        ga_schedule,
        bounds,
        scenario,
        rng=random.Random(42)
    )

    ref = evaluate(
        baseline_schedule(scenario), scenario
    )

    ga_fitness = evaluate(
        ga_schedule, scenario, ref=ref
    )["fitness"]

    print("GA Schedule:", ga_schedule)
    print("GA Fitness:", ga_fitness)

    print("\nLocal Search Schedule:", improved_schedule)
    print("Local Search Fitness:", improved_fitness)
