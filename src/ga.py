import random
import math
from scipy.stats import qmc
from src.fitness import DEFAULT_SCENARIO, baseline_schedule, evaluate


DEFAULT_PARAMS = {
   "population_size": 50,
   "generations": 100,
   "crossover_probability": 0.8,
   "mutation_probability": 0.1,
   "init_method": "random",   # "random" or "sobol"
   
}

def get_bounds(appliances):
   # اول وأخر وقت مسموح يبدأ فيه كل جهاز
   bounds = []
   for a in appliances:
      low = a["earliest_start"]
      high = min(a["latest_end"], 24) - a["duration_slots"]
      bounds.append((low, high))
   return bounds

def random_schedule(bounds):
   return [random.randint(low, high) for low, high in bounds]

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

def tournament(population, scores, size=3):
   # اختار 3 عشوائي وهات أحسن واحد فيهم
   candidates = random.sample(range(len(population)), size)
   winner = min(candidates, key=lambda i: scores[i])
   return population[winner][:]

def crossover(parent_a, parent_b, prob):
   if random.random() < prob:
      cut = random.randrange(1, len(parent_a))
      return parent_a[:cut] + parent_b[cut:], parent_b[:cut] + parent_a[cut:]
   return parent_a[:], parent_b[:]

def mutate(child, bounds, prob):
   for i, (low, high) in enumerate(bounds):
      if random.random() < prob:
         child[i] = random.randint(low, high)
   return child

def run_ga(appliances, params=None, seed=None, scenario=None):
   params = {**DEFAULT_PARAMS, **(params or {})}
   # merge def parameter with users parameters
   scenario = scenario or DEFAULT_SCENARIO
   ref = evaluate(baseline_schedule(scenario), scenario)
   random.seed(seed)

   bounds = get_bounds(appliances)
   pop_size = params["population_size"]

   # Initial population + الـ baseline عشان نقارن بيه
   if params["init_method"] == "sobol":
      population = sobol_population(bounds, pop_size, seed=seed)
   else:
      population = [random_schedule(bounds) for _ in range(pop_size)]

   population[0] = baseline_schedule(scenario)

   best_schedule, best_fitness = None, float("inf")
   history = {"best_fitness": [], "average_fitness": []}

   for _ in range(params["generations"]):
      scores = [evaluate(s, scenario, ref=ref)["fitness"] for s in population]

      # حدّث أحسن حل
      i = scores.index(min(scores))
      if scores[i] < best_fitness:
         best_fitness = scores[i]
         best_schedule = population[i][:]

      history["best_fitness"].append(best_fitness)
      history["average_fitness"].append(sum(scores) / pop_size)

      # Elitism: أحسن 2 يعدوا زي ما هم
      ranked = sorted(zip(scores, population), key=lambda x: x[0])
      next_population = [s[:] for _, s in ranked[:2]]

      # كمّل الجيل بـ selection + crossover + mutation
      while len(next_population) < pop_size:
         a = tournament(population, scores)
         b = tournament(population, scores)
         c1, c2 = crossover(a, b, params["crossover_probability"])
         next_population.append(mutate(c1, bounds, params["mutation_probability"]))
         if len(next_population) < pop_size:
               next_population.append(mutate(c2, bounds, params["mutation_probability"]))

      population = next_population

   return best_schedule, history