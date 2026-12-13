"""
True convergence curves: mean best fitness at every generation (30 seeds).
Run from the project root AFTER `python -m src.PLOTS`:
   python -m extra.convergence
"""
import statistics
from pathlib import Path

import matplotlib.pyplot as plt

import main
from src import models
from src.fitness import baseline_schedule, evaluate

N_SEEDS = 30
GENERATIONS = 100
OUT = Path("report/plots")
OUT.mkdir(parents=True, exist_ok=True)

LABELS = {
   "no_solar_unoptimised": "No solar, unoptimised",
   "no_solar_optimised": "No solar, optimised",
   "solar_summer_optimised": "Solar summer",
   "solar_winter_optimised": "Solar winter",
   "dual_ev_solar_optimised": "Dual EV + solar",
}

algorithms = {"GA": main.run_ga, "MA": main.load_run_ma()}
params = {**main.PARAMS, "generations": GENERATIONS}

curves = {}  # (scenario, alg) -> (mean_fit, std_fit, mean_evals)
for name in LABELS:
   scenario = models.get_scenario(name)
   for alg, fn in algorithms.items():
      fits, evals = [], []
      for seed in range(N_SEEDS):
         _, h = fn(scenario, params, seed)
         fits.append(h["best_fitness"])
         evals.append(h["evaluations"])
      n = len(fits[0])
      mean_f = [statistics.mean(f[g] for f in fits) for g in range(n)]
      std_f = [statistics.stdev(f[g] for f in fits) for g in range(n)]
      mean_e = [statistics.mean(e[g] for e in evals) for g in range(n)]
      curves[(name, alg)] = (mean_f, std_f, mean_e)
   print(name, "done")

def draw(x_of, xlabel, title, filename):
   fig, axes = plt.subplots(2, 3, figsize=(16, 9))
   axes = axes.flatten()
   for ax, name in zip(axes, LABELS):
      for alg in ("GA", "MA"):
         mean_f, std_f, mean_e = curves[(name, alg)]
         x = x_of(mean_e)[1:]
         y = mean_f[1:]
         ax.plot(x, y, linewidth=2, label=alg)
         if filename.startswith("05"):
               lo = [m - s for m, s in zip(y, std_f[1:])]
               hi = [m + s for m, s in zip(y, std_f[1:])]
               ax.fill_between(x, lo, hi, alpha=0.15)
      ax.set_title(LABELS[name])
      ax.set_xlabel(xlabel)
      ax.set_ylabel("Mean best fitness")
      ax.grid(alpha=0.3)
      ax.legend()
   axes[-1].set_visible(False)
   fig.suptitle(title, fontsize=15, fontweight="bold")
   fig.tight_layout()
   fig.savefig(OUT / filename, dpi=200, bbox_inches="tight")
   plt.close(fig)
   print("saved", OUT / filename)

draw(lambda e: list(range(len(e))), "Generation",
   "Convergence per generation (mean of 30 runs, shaded = ±1 SD)",
   "05_convergence_per_generation.png")

draw(lambda e: e, "Unique fitness evaluations",
   "Best fitness versus evaluations (mean of 30 runs)",
   "06_fitness_vs_evaluations.png")