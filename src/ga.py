import random
import math
from scipy.stats import qmc
from src.fitness import DEFAULT_SCENARIO, baseline_schedule, evaluate


DEFAULT_PARAMS = {
   "population_size": 50,
   "generations": 100,
   "crossover_probability": 0.8,
   "mutation_probability": 0.1,
   "tournament_size": 3,
   "elitism": 2,
   "init_method": "random",   # "random" or "sobol"
   "seed_baseline": True,
}

def get_bounds(appliances):
   # اول وأخر وقت مسموح يبدأ فيه كل جهاز
   bounds = []
   for a in appliances:
      low = a["earliest_start"]
      high = min(a["latest_end"], 24) - a["duration_slots"]
      if high < low:
         raise ValueError(f"[{a['name']}] window is shorter than its duration.")
      bounds.append((low, high))
   return bounds

def check_params(params):
   if params["tournament_size"] > params["population_size"]:
      raise ValueError("tournament_size cannot exceed population_size.")
   if not 0 <= params["elitism"] < params["population_size"]:
      raise ValueError("elitism must be between 0 and population_size - 1.")

def random_population(bounds, pop_size, rng):
   return [[rng.randint(low, high) for low, high in bounds]
            for _ in range(pop_size)]

def sobol_population(bounds, pop_size, seed=None):
   d = len(bounds)  # one dimension per appliance
   sampler = qmc.Sobol(d=d, scramble=True, seed=seed)

   # Sobol بيشتغل أحسن مع عدد نقط = power of 2
   m = math.ceil(math.log2(pop_size))
   points = sampler.random_base2(m=m)[:pop_size]  # values in [0, 1)

   population = []
   for p in points:
      # map [0,1) -> integer in [low, high]
      ind = [min(high, low + int(u * (high - low + 1)))
               for u, (low, high) in zip(p, bounds)]
      population.append(ind)
   return population

def tournament(population, scores, rng, size=3):
   # اختار size عشوائي وهات أحسن واحد فيهم
   candidates = rng.sample(range(len(population)), size)
   winner = min(candidates, key=lambda i: scores[i])
   return population[winner][:]

# one point crossover
def crossover(parent_a, parent_b, prob, rng):
   if rng.random() < prob:
      cut = rng.randrange(1, len(parent_a))
      return parent_a[  :cut] + parent_b[cut:  ], parent_b[:cut] + parent_a[cut:]
   return parent_a[:], parent_b[:]

# CHROMOSOME = list[int]  # list of start times (GENES) for each appliance
#  GENE IS THE START TIME OF APPLIANCE I

def mutate(child, bounds, prob, rng):
   for i, (low, high) in enumerate(bounds):
      if rng.random() < prob:
         # if rng < 0.1 
         child[i] = rng.randint(low, high)
   return child

def run_ga(scenario=None, params=None, seed=None):
   params = {**DEFAULT_PARAMS, **(params or {})}
   # merge default parameter with users parameters
   check_params(params)

   scenario = scenario or DEFAULT_SCENARIO
   ref = evaluate(baseline_schedule(scenario), scenario)

   rng = random.Random(seed)

   bounds = get_bounds(scenario["appliances"])
   pop_size = params["population_size"]

   # Initial population (+ the baseline schedule if seed_baseline).
   if params["init_method"] == "sobol":
      population = sobol_population(bounds, pop_size, seed=seed)
   else:
      population = random_population(bounds, pop_size, rng)

   if params["seed_baseline"]:
      population[0] = baseline_schedule(scenario)

   best_schedule, best_fitness = None, float("inf")
   # history[g] = state after g generations (index 0 = the initial population)
   history = {"best_fitness": [], "average_fitness": [], "evaluations": []}
   evaluations = 0
   cache = {}        # chromosome (tuple) -> fitness

   #  Evaluate fitness of a chromosome, caching results to avoid repeated evaluations.
   def fitness_of(s):
      nonlocal evaluations
      key = tuple(s)
      if key not in cache:
         cache[key] = evaluate(s, scenario, ref=ref)["fitness"]
         evaluations += 1
      return cache[key]

   # Score a population, update the best solution and the history
   def record(population):
      nonlocal best_schedule, best_fitness
      scores = [fitness_of(s) for s in population]

      # find the best schedule in the current population
      i = scores.index(min(scores))
      if scores[i] < best_fitness:
         best_fitness = scores[i]
         best_schedule = population[i][:]

      history["best_fitness"].append(best_fitness)
      history["average_fitness"].append(sum(scores) / pop_size)
      history["evaluations"].append(evaluations)
      return scores

   for _ in range(params["generations"]):
      scores = record(population)

      # Elitism: أحسن (elitism) يعدوا زي ما هم
      ranked = sorted(zip(scores, population), key=lambda x: x[0])
      next_population = [s[:] for _, s in ranked[:params["elitism"]]]

      # كمّل الجيل بـ selection + crossover + mutation
      while len(next_population) < pop_size:
         a = tournament(population, scores, rng, params["tournament_size"])
         b = tournament(population, scores, rng, params["tournament_size"])
         c1, c2 = crossover(a, b, params["crossover_probability"], rng)
         next_population.append(mutate(c1, bounds, params["mutation_probability"], rng))
         if len(next_population) < pop_size:
               next_population.append(mutate(c2, bounds, params["mutation_probability"], rng))
      population = next_population

   #  Evaluate the final population to update best_schedule and best_fitness
   record(population)
   history["total_evaluations"] = evaluations
   return best_schedule, history