import random
from src.fitness import evaluate, baseline_schedule, DEFAULT_SCENARIO
from src.models import validate_schedule


def generate_neighbors(schedule, bounds, n_neighbors=5, rng=random):
    possible_neighbors = []

    for i in range(len(schedule)):
        low, high = bounds[i]
        for direction in [-1, 1]:
            new_start = schedule[i] + direction
            if low <= new_start <= high:
                neighbor = schedule[:]
                neighbor[i] = new_start
                possible_neighbors.append(neighbor)

    rng.shuffle(possible_neighbors)
    return possible_neighbors[:n_neighbors]


def local_search(schedule, bounds, scenario=None, max_iterations=50, ref=None, rng=random):
    scenario = scenario or DEFAULT_SCENARIO
    if ref is None:
        ref = evaluate(baseline_schedule(scenario), scenario)

    current_schedule = schedule[:]
    current_fitness = evaluate(current_schedule, scenario, ref=ref)["fitness"]

    for _ in range(max_iterations):
        neighbors = generate_neighbors(current_schedule, bounds, rng=rng)
        if not neighbors:
            break

        best_neighbor = None
        best_neighbor_fitness = current_fitness

        for neighbor in neighbors:
            fitness = evaluate(neighbor, scenario, ref=ref)["fitness"]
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
    appliances = scenario["appliances"]
    bounds = get_bounds(appliances)

    ga_schedule, history = run_ga(scenario, None, 42)
    improved_schedule, improved_fitness = local_search(
        ga_schedule, bounds, scenario, rng=random.Random(42))

    ref = evaluate(baseline_schedule(scenario), scenario)
    ga_fitness = evaluate(ga_schedule, scenario, ref=ref)["fitness"]
    violations = validate_schedule(improved_schedule, appliances)

    print("GA Schedule:", ga_schedule)
    print("GA Fitness:", ga_fitness)
    print("\nLocal Search Schedule:", improved_schedule)
    print("Local Search Fitness:", improved_fitness)
    print("\nValidation Results:")
    if not violations:
        print("Schedule is VALID - No violations found.")
    else:
        for violation in violations:
            print(violation)