from copy import deepcopy
from numbers import Integral

from data.data import (
    NUM_SLOTS,
    PEAK_THRESHOLD_KW,
    APPLIANCES,
    PRICE_TIERS,
    SOLAR_GEN,
    BASELINE_LOAD,
)

_SECOND_EV = {
    "name"           : "EV Charger 2 (Second Car)",
    "power_kw"       : 7.4,
    "duration_slots" : 3,
    "interruptible"  : True,
    "earliest_start" : 8,
    "latest_end"     : 23,
    "default_start"  : 18,
}

_WINTER_SOLAR = [v * 0.50 for v in SOLAR_GEN]

SCENARIOS = {

    #Scenario A : No solar, no optimisation (pure baseline reference)
    "no_solar_unoptimised": {
        "description" : "Standard home — no solar panels, appliances run at user's default times",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : [0.0] * NUM_SLOTS,
        "baseline"    : BASELINE_LOAD,
    },

    #Scenario B : No solar, GA + MA optimised
    "no_solar_optimised": {
        "description" : "Standard home — no solar, GA+MA schedule appliances for minimum cost",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : [0.0] * NUM_SLOTS,
        "baseline"    : BASELINE_LOAD,
    },

    #Scenario C : Solar panels, summer day 
    "solar_summer_optimised": {
        "description" : "Home with 4 kWp solar PV — summer day (high generation), GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : SOLAR_GEN,
        "baseline"    : BASELINE_LOAD,
    },

    #Scenario D : Solar panels, winter day 
    "solar_winter_optimised": {
        "description" : "Home with 4 kWp solar PV — winter day (~50 % generation), GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : _WINTER_SOLAR,
        "baseline"    : BASELINE_LOAD,
    },

    #Scenario E : High EV demand stress test
    "dual_ev_solar_optimised": {
        "description" : "Two EVs + solar — stress test for peak shaving, GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES) + [deepcopy(_SECOND_EV)],
        "prices"      : PRICE_TIERS,
        "solar_gen"   : SOLAR_GEN,
        "baseline"    : BASELINE_LOAD,
    },
}

def get_scenario(name: str) -> dict:
    if name not in SCENARIOS:
        available = ", ".join(SCENARIOS.keys())
        raise KeyError(f"Unknown scenario '{name}'. Available: {available}")
    return deepcopy(SCENARIOS[name])


# added code

def build_appliance_schedule(
    start_time: int, appliance: dict,
    current_load: list[float] | None = None,
    prices: list[float] | None = None,
    solar_gen: list[float] | None = None,
    baseline: list[float] | None = None,) -> list[int]:

    schedule = [0] * NUM_SLOTS

    duration = appliance["duration_slots"]
    latest_end = appliance["latest_end"]

    if not appliance["earliest_start"] <= start_time < latest_end:
        raise ValueError("Start time is outside the allowed window.")
    # check

    if latest_end - start_time < duration:
        raise ValueError("Not enough available slots to complete appliance operation.")

    if current_load is None:
        current_load = [0.0] * NUM_SLOTS

    if prices is None:
        prices = PRICE_TIERS

    if solar_gen is None:
        solar_gen = SOLAR_GEN

    if baseline is None:
        baseline = BASELINE_LOAD

    profiles = [current_load, prices, solar_gen, baseline]

    if any(len(profile) != NUM_SLOTS for profile in profiles):
        raise ValueError("All hourly profiles must contain exactly 24 values.")

    # Non-interruptible appliance: run continuously.
    if not appliance["interruptible"]:

        for hour in range(start_time, start_time + duration):
            schedule[hour] = 1

        return schedule

    # Interruptible appliance: the first operating hour is fixed.
    schedule[start_time] = 1

    remaining = duration - 1
    candidate_prices = prices[start_time + 1:latest_end]
    max_possible_cost = max(candidate_prices, default=0.0) * appliance["power_kw"]

    def calculate_slot_score(hour: int) -> float:

        existing_load = baseline[hour] + current_load[hour]

        projected_load = existing_load + appliance["power_kw"]

        # suppose solar gen is huge grid_before = grid_after
        grid_before = max(existing_load - solar_gen[hour], 0.0)

        grid_after = max(projected_load - solar_gen[hour], 0.0)

        additional_cost = prices[hour] * (grid_after - grid_before)
        
        if max_possible_cost > 0:
            price_score = additional_cost / max_possible_cost
        else:
            price_score = 0.0

        if PEAK_THRESHOLD_KW > 0:
            # load score computed by grid load after adding appliance, normalized by peak threshold
            load_score = grid_after / PEAK_THRESHOLD_KW
        else:
            load_score = grid_after  # if no threshold, just use the grid load as score

        return price_score + load_score

    # Evaluate all available hours after the fixed start time.
    candidate_hours = range(start_time + 1, latest_end)

    # Choose the hours with the lowest scores.
    best_hours = sorted(candidate_hours, key=calculate_slot_score)[:remaining]

    for hour in best_hours:
        schedule[hour] = 1

    return schedule

# compute appliances load without baseline
def compute_shiftable_profile(
    start_times: list[int],
    appliances: list[dict] | None = None,
    prices: list[float] | None = None,
    solar_gen: list[float] | None = None,
    baseline: list[float] | None = None,) -> list[float]:

    if appliances is None:
        appliances = APPLIANCES

    if prices is None:
        prices = PRICE_TIERS

    if solar_gen is None:
        solar_gen = SOLAR_GEN

    if baseline is None:
        baseline = BASELINE_LOAD

    if len(start_times) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")

    if any(isinstance(start, bool) or not isinstance(start, Integral)
            or not 0 <= start < NUM_SLOTS for start in start_times):
        raise ValueError("Start hours must be integers between 0 and 23.")

    profile = [0.0] * NUM_SLOTS

    for start, appliance in zip(start_times, appliances):

        appliance_schedule = build_appliance_schedule(
            start_time=start,
            appliance=appliance,
            current_load=profile,
            prices=prices,
            solar_gen=solar_gen,
            baseline=baseline,
        )

        if sum(appliance_schedule) != appliance["duration_slots"]:
            raise ValueError(
                f"[{appliance['name']}] could not complete its required operating time."
            )

        for hour, is_running in enumerate(appliance_schedule):

            if is_running:
                profile[hour] += appliance["power_kw"]

    return profile

def compute_energy_cost(start_times: list[int],
                        appliances: list[dict]  | None = None,
                        prices    : list[float] | None = None,
                        solar_gen : list[float] | None = None,
                        baseline  : list[float] | None = None) -> float:
    if appliances is None:
        appliances = APPLIANCES
    if prices is None:
        prices = PRICE_TIERS
    if solar_gen is None:
        solar_gen = SOLAR_GEN
    if baseline is None:
        baseline = BASELINE_LOAD

    shiftable = compute_shiftable_profile(
    start_times,
    appliances,
    prices=prices,
    solar_gen=solar_gen,
    baseline=baseline,)

    total_cost = 0.0
    for t in range(NUM_SLOTS):
        net = baseline[t] + shiftable[t] - solar_gen[t]
        total_cost += prices[t] * max(net, 0.0)
    return round(total_cost, 4)

def compute_peak_load( 
    start_times: list[int],
    appliances: list[dict] | None = None,
    baseline: list[float] | None = None,
    prices: list[float] | None = None,
    solar_gen: list[float] | None = None,) -> float:

    if appliances is None:
        appliances = APPLIANCES

    if baseline is None:
        baseline = BASELINE_LOAD

    if prices is None:
        prices = PRICE_TIERS

    if solar_gen is None:
        solar_gen = SOLAR_GEN

    shiftable = compute_shiftable_profile(
        start_times,
        appliances,
        prices=prices,
        solar_gen=solar_gen,
        baseline=baseline,
    )

    grid_load = [
        max(b + s - solar, 0.0)
        for b, s, solar in zip(baseline, shiftable, solar_gen)
    ]

    return max(grid_load)

def validate_schedule(start_times: list[int], 
                    appliances: list[dict] | None = None) -> list[str]:
    if appliances is None:
        appliances = APPLIANCES

    if len(start_times) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")
    
    if any(isinstance(start, bool) or not isinstance(start, Integral)
            or not 0 <= start < NUM_SLOTS for start in start_times):
        raise ValueError("Start hours must be integers between 0 and 23.")

    violations = []
    for i, (start, appl) in enumerate(zip(start_times, appliances)):
        if start < appl["earliest_start"]:
            violations.append(
                f"[{appl['name']}] starts at slot {start}, "
                f"before earliest_start={appl['earliest_start']}"
            )

        available_slots = appl["latest_end"] - start

        if available_slots < appl["duration_slots"]:
            violations.append(
                f"[{appl['name']}] cannot fit its required "
                f"{appl['duration_slots']} operating slots "
                f"before latest_end={appl['latest_end']}"
            )
    return violations
