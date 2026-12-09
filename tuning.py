
import os

import main
from src.fitness import baseline_schedule, evaluate

# Two different scenarios are enough (the others behave the same).
TUNING_SCENARIOS = ["solar_summer_optimised", "dual_ev_solar_optimised"]

# With 50 generations every setting reaches the same result, so nothing can be
# compared. A small budget shows the difference between settings.
main.TUNING_GENERATIONS = 5 if main.QUICK else 10

if __name__ == "__main__":
    algorithms = {"GA": main.run_ga}
    run_ma = main.load_run_ma()
    if run_ma is not None:
        algorithms["MA"] = run_ma

    names = [n for n in TUNING_SCENARIOS if n in main.SCENARIOS]
    if not names:
        raise SystemExit("None of TUNING_SCENARIOS exists in models.SCENARIOS")

    rows = []
    for name in names:
        scenario = main.SCENARIOS[name]
        ref = evaluate(baseline_schedule(scenario), scenario)
        rows += main.tune(algorithms, name, scenario, ref)

    os.makedirs("results", exist_ok=True)
    main.save_csv("results/tuning.csv", rows)