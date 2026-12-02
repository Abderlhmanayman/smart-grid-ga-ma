from copy import deepcopy
from numbers import Integral

from data.data import (
    NUM_SLOTS,
    PEAK_THRESHOLD_KW,
    PENALTY_WEIGHT,
    APPLIANCES,
    PRICE_TIERS,
    SOLAR_GEN,
    BASELINE_LOAD,
)

_SECOND_EV = {
    "name"           : "EV Charger 2  (Second Car)",
    "power_kw"       : 7.4,
    "duration_slots" : 3,
    "interruptible"  : True,
    "earliest_start" : 17,
    "latest_end"     : 24,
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
def build_appliance_schedule(start_time: int, appliance: dict) -> list[int]:
    schedule = [0] * NUM_SLOTS

    duration = appliance["duration_slots"]
    latest_end = appliance["latest_end"]

    if not appliance["earliest_start"] <= start_time < latest_end:
        raise ValueError("Start time is outside the allowed window.")

    if latest_end - start_time < duration:
        raise ValueError("Not enough available slots to complete appliance operation.")


    if not appliance["interruptible"]:
        if start_time + duration > latest_end:
            raise ValueError("Not enough time to complete appliance operation.")

        for hour in range(start_time, start_time + duration):
            schedule[hour] = 1

    else:
        remaining = duration

        for hour in range(start_time, latest_end):
            if remaining == 0:
                break

            schedule[hour] = 1
            remaining -= 1

    return schedule

def compute_load_profile(start_times: list[int],
                          appliances: list[dict] | None = None) -> list[float]:
    if appliances is None:
        appliances = APPLIANCES

    if len(start_times) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")

    if any(isinstance(start, bool) or not isinstance(start, Integral)
           or not 0 <= start < NUM_SLOTS for start in start_times):
        raise ValueError("Start hours must be integers between 0 and 23.")

    profile = [0.0] * NUM_SLOTS

    for start, appliance in zip(start_times, appliances):
        appliance_schedule = build_appliance_schedule(start, appliance)

        active_slots = 0

        for hour in range(start, appliance["latest_end"]):
            if appliance_schedule[hour] == 1:
                profile[hour] += appliance["power_kw"]
                active_slots += 1

            if active_slots == appliance["duration_slots"]:
                break

        if active_slots != appliance["duration_slots"]:
            raise ValueError(
                f"[{appliance['name']}] could not complete its required operating time."
            )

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

    shiftable = compute_load_profile(start_times, appliances)
    total_cost = 0.0
    for t in range(NUM_SLOTS):
        net = baseline[t] + shiftable[t] - solar_gen[t]
        total_cost += prices[t] * max(net, 0.0)
    return round(total_cost, 4)


def compute_peak_load(start_times: list[int],
                    appliances: list[dict]  | None = None,
                    baseline  : list[float] | None = None) -> float:
    if appliances is None:
        appliances = APPLIANCES
    if baseline is None:
        baseline = BASELINE_LOAD

    shiftable = compute_load_profile(start_times, appliances)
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



# Quick test

def print_summary():
    """Print a human-readable summary of all loaded data."""
    print("=" * 60)
    print("  Smart Grid Data & Scenarios — Data Summary")
    print("=" * 60)

    print(f"\n{'APPLIANCES':─<40}  ({len(APPLIANCES)} devices)")
    header = f"  {'Name':<22} {'kW':>5}  {'Slots':>5}  {'Interruptible':>13}  {'Window'}"
    print(header)
    for a in APPLIANCES:
        window = f"{a['earliest_start']:02d}:00 → {a['latest_end']:02d}:00"
        print(f"  {a['name']:<22} {a['power_kw']:>5.1f}  {a['duration_slots']:>5}  "
            f"{'Yes' if a['interruptible'] else 'No':>13}  {window}")

    print(f"\n{'PRICE_TIERS (£/kWh)':─<40}")
    for i, p in enumerate(PRICE_TIERS):
        bar = "█" * int(p * 100)
        print(f"  {i:02d}:00  {p:.2f}  {bar}")

    print(f"\n{'SOLAR_GEN (kW)':─<40}")
    peak_solar = max(SOLAR_GEN)
    for i, g in enumerate(SOLAR_GEN):
        bar = "▓" * int(g / peak_solar * 20) if peak_solar > 0 else ""
        print(f"  {i:02d}:00  {g:.1f}  {bar}")

    print(f"\n{'SCENARIOS':─<40}  ({len(SCENARIOS)} scenarios)")
    for key, sc in SCENARIOS.items():
        n_appliances = len(sc["appliances"])
        solar_flag   = "☀ Solar" if any(v > 0 for v in sc["solar_gen"]) else "○ No solar"
        print(f"  [{key}]")
        print(f"    {sc['description']}")
        print(f"    Appliances: {n_appliances}  |  {solar_flag}")

    print(f"\n{'CONSTANTS':─<40}")
    print(f"  NUM_SLOTS        = {NUM_SLOTS}")
    print(f"  PEAK_THRESHOLD   = {PEAK_THRESHOLD_KW} kW")
    print(f"  PENALTY_WEIGHT   = {PENALTY_WEIGHT}")

    # ── Demo: validate a sample schedule ──────────────────
    print(f"\n{'DEMO — Sample schedule validation':─<40}")
    sample_starts = [9, 20, 7, 8, 6, 10, 10]   # one start slot per appliance
    violations    = validate_schedule(sample_starts)
    cost          = compute_energy_cost(sample_starts, solar_gen=[0.0] * NUM_SLOTS)
    cost_solar    = compute_energy_cost(sample_starts)
    peak          = compute_peak_load(sample_starts)

    print(f"  Schedule  : {sample_starts}")
    print(f"  Violations: {violations if violations else 'None — fully feasible ✓'}")
    print(f"  Cost (no solar) : £{cost:.4f}")
    print(f"  Cost (w/ solar) : £{cost_solar:.4f}")
    print(f"  Peak load       : {peak:.2f} kW")
    print("=" * 60)

if __name__ == "__main__":
    print_summary()