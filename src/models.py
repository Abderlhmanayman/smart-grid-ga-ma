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
    "earliest_start" : 17,
    "latest_end"     : 24,
    "default_start"  : 17,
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
    # schedule[8] = 1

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

    return max(b + s for b, s in zip(baseline, shiftable))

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



###################### Quick test
{
# def print_summary():
#     """Print a human-readable summary of all loaded data."""
#     print("=" * 60)
#     print("  Smart Grid Data & Scenarios — Data Summary")
#     print("=" * 60)

#     print(f"\n{'APPLIANCES':─<40}  ({len(APPLIANCES)} devices)")
#     header = f"  {'Name':<22} {'kW':>5}  {'Slots':>5}  {'Interruptible':>13}  {'Window'}"
#     print(header)
#     for a in APPLIANCES:
#         window = f"{a['earliest_start']:02d}:00 → {a['latest_end']:02d}:00"
#         print(f"  {a['name']:<22} {a['power_kw']:>5.1f}  {a['duration_slots']:>5}  "
#             f"{'Yes' if a['interruptible'] else 'No':>13}  {window}")

#     print(f"\n{'PRICE_TIERS (£/kWh)':─<40}")
#     for i, p in enumerate(PRICE_TIERS):
#         bar = "█" * int(p * 100)
#         print(f"  {i:02d}:00  {p:.2f}  {bar}")

#     print(f"\n{'SOLAR_GEN (kW)':─<40}")
#     peak_solar = max(SOLAR_GEN)
#     for i, g in enumerate(SOLAR_GEN):
#         bar = "▓" * int(g / peak_solar * 20) if peak_solar > 0 else ""
#         print(f"  {i:02d}:00  {g:.1f}  {bar}")

#     print(f"\n{'SCENARIOS':─<40}  ({len(SCENARIOS)} scenarios)")
#     for key, sc in SCENARIOS.items():
#         n_appliances = len(sc["appliances"])
#         solar_flag   = "☀ Solar" if any(v > 0 for v in sc["solar_gen"]) else "○ No solar"
#         print(f"  [{key}]")
#         print(f"    {sc['description']}")
#         print(f"    Appliances: {n_appliances}  |  {solar_flag}")

#     print(f"\n{'CONSTANTS':─<40}")
#     print(f"  NUM_SLOTS        = {NUM_SLOTS}")
#     print(f"  PEAK_THRESHOLD   = {PEAK_THRESHOLD_KW} kW")
#     print(f"  PENALTY_WEIGHT   = {PENALTY_WEIGHT}")

#     # ── Demo: validate a sample schedule ──────────────────
#     print(f"\n{'DEMO — Sample schedule validation':─<40}")
#     sample_starts = [9, 20, 7, 8, 6, 10, 10]   # one start slot per appliance
#     violations    = validate_schedule(sample_starts)
#     cost          = compute_energy_cost(sample_starts, solar_gen=[0.0] * NUM_SLOTS)
#     cost_solar    = compute_energy_cost(sample_starts)
#     peak          = compute_peak_load(sample_starts)

#     print(f"  Schedule  : {sample_starts}")
#     print(f"  Violations: {violations if violations else 'None — fully feasible ✓'}")
#     print(f"  Cost (no solar) : £{cost:.4f}")
#     print(f"  Cost (w/ solar) : £{cost_solar:.4f}")
#     print(f"  Peak load       : {peak:.2f} kW")
#     print("=" * 60)


#     # Test 6: All Scenario Integration
#     print("\n--- All Scenarios Integration Test ---")

#     base_starts = [9, 20, 7, 8, 6, 10, 10]

#     for scenario_name in SCENARIOS:

#         scenario = get_scenario(scenario_name)

#         starts = base_starts.copy()

#         if len(scenario["appliances"]) == 8:
#             starts.append(17)

#         appliances = scenario["appliances"]

#         violations = validate_schedule(starts, appliances)

#         assert not violations, f"{scenario_name}: {violations}"

#         profile = compute_shiftable_profile(
#             starts,
#             appliances=appliances,
#             prices=scenario["prices"],
#             solar_gen=scenario["solar_gen"],
#             baseline=scenario["baseline"],
#         )

#         cost = compute_energy_cost(
#             starts,
#             appliances=appliances,
#             prices=scenario["prices"],
#             solar_gen=scenario["solar_gen"],
#             baseline=scenario["baseline"],
#         )

#         peak = compute_peak_load(
#             starts,
#             appliances=appliances,
#             baseline=scenario["baseline"],
#             prices=scenario["prices"],
#             solar_gen=scenario["solar_gen"],
#         )

#         assert len(profile) == NUM_SLOTS

#         print(
#             f"{scenario_name}: "
#             f"Devices={len(appliances)}, "
#             f"Cost=£{cost:.4f}, "
#             f"Peak={peak:.2f} kW"
#         )

#     print("All 5 scenarios passed!")

# if __name__ == "__main__":
#     print_summary()

#     print("\n--- Decoder Tests ---")

#     def active_hours(schedule):
#         return [
#             hour for hour, running in enumerate(schedule)
#             if running == 1
#         ]

#     # Test 1: Non-interruptible appliance
#     washing_schedule = build_appliance_schedule(
#         start_time=9,
#         appliance=APPLIANCES[0]
#     )

#     print("\nTest 1 - Washing Machine:")
#     print("Active hours:", active_hours(washing_schedule))

#     assert active_hours(washing_schedule) == [9, 10]
#     print("PASS")


#     # Test 2: Price-aware scheduling
#     test_prices = [0.0] * NUM_SLOTS
#     test_prices[19:24] = [0.50, 0.40, 0.10, 0.30, 0.05]

#     ev_schedule = build_appliance_schedule(
#         start_time=18,
#         appliance=APPLIANCES[1],
#         current_load=[0.0] * NUM_SLOTS,
#         prices=test_prices,
#         solar_gen=[0.0] * NUM_SLOTS,
#         baseline=[0.0] * NUM_SLOTS
#     )

#     print("\nTest 2 - Price-aware EV:")
#     print("Active hours:", active_hours(ev_schedule))

#     assert active_hours(ev_schedule) == [18, 21, 22, 23]
#     print("PASS")


#     # Test 3: Load-aware scheduling
#     test_appliance = {
#         "name": "Test Appliance",
#         "power_kw": 1.0,
#         "duration_slots": 2,
#         "interruptible": True,
#         "earliest_start": 1,
#         "latest_end": 6
#     }

#     test_load = [0.0] * NUM_SLOTS
#     test_load[2] = 7.0
#     test_load[4] = 4.0
#     test_load[5] = 2.0

#     load_schedule = build_appliance_schedule(
#         start_time=1,
#         appliance=test_appliance,
#         current_load=test_load,
#         prices=[0.10] * NUM_SLOTS,
#         solar_gen=[0.0] * NUM_SLOTS,
#         baseline=[0.0] * NUM_SLOTS
#     )

#     print("\nTest 3 - Load-aware scheduling:")
#     print("Active hours:", active_hours(load_schedule))

#     assert active_hours(load_schedule) == [1, 3]
#     print("PASS")


#     # Test 4: Solar-aware scheduling
#     test_solar = [0.0] * NUM_SLOTS
#     test_solar[2] = 2.0

#     solar_schedule = build_appliance_schedule(
#         start_time=1,
#         appliance=test_appliance,
#         current_load=[0.0] * NUM_SLOTS,
#         prices=[0.10] * NUM_SLOTS,
#         solar_gen=test_solar,
#         baseline=[0.0] * NUM_SLOTS
#     )

#     print("\nTest 4 - Solar-aware scheduling:")
#     print("Active hours:", active_hours(solar_schedule))

#     assert active_hours(solar_schedule) == [1, 2]
#     print("PASS")


#     # Test 5: Full load profile and calculations
#     sample_starts = [9, 20, 7, 8, 6, 10, 10]

#     violations = validate_schedule(sample_starts)

#     assert not violations, f"Unexpected violations: {violations}"

#     profile = compute_shiftable_profile(sample_starts)
#     cost = compute_energy_cost(sample_starts)
#     peak = compute_peak_load(sample_starts)

#     print("\nTest 5 - Full Model Integration:")
#     print("Load profile:", [round(v, 2) for v in profile])
#     print(f"Energy cost: £{cost:.4f}")
#     print(f"Peak load: {peak:.2f} kW")
#     print("PASS")

#     print("\nAll Decoder Tests Passed!")
}