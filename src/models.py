# ============================================================
# models.py
# Smart Grid Energy Load Balancing — Scenarios & Model Utilities
#
# Imports the shared data module from the project's data package.
# ============================================================

from copy import deepcopy
from numbers import Integral  # Updated: reject non-integer and boolean start slots.

from data.data import (  # Updated: data.py is stored under the data/ package.
    NUM_SLOTS,
    PEAK_THRESHOLD_KW,
    PENALTY_WEIGHT,
    APPLIANCES,
    PRICE_TIERS,
    SOLAR_GEN,
    BASELINE_LOAD,
)

# ============================================================
# SECTION 1 — SCENARIOS
# ============================================================

# ════════════════════════════════════════════════════════════
#  SECTION 6 — SCENARIOS
# ════════════════════════════════════════════════════════════
#
#  Each scenario is a self-contained test case.
#  Keys:
#    description  — human-readable label
#    appliances   — list of appliance dicts (may differ per scenario)
#    prices       — 24-slot price list
#    solar_gen    — 24-slot solar generation list
#    baseline     — 24-slot always-on load
# ────────────────────────────────────────────────────────────

_SECOND_EV = {
    "name"           : "EV Charger 2  (Second Car)",
    "power_kw"       : 7.4,
    "duration_slots" : 3,
    "interruptible"  : True,
    "earliest_start" : 17,
    "latest_end"     : 24,
}

_WINTER_SOLAR = [v * 0.50 for v in SOLAR_GEN]   # ~50 % less generation in winter

SCENARIOS = {

    # ── Scenario A : No solar, no optimisation (pure baseline reference) ──
    "no_solar_unoptimised": {
        "description" : "Standard home — no solar panels, appliances run at user's default times",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : [0.0] * NUM_SLOTS,
        "baseline"    : BASELINE_LOAD,
    },

    # ── Scenario B : No solar, GA + MA optimised ─────────────────────────
    "no_solar_optimised": {
        "description" : "Standard home — no solar, GA+MA schedule appliances for minimum cost",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : [0.0] * NUM_SLOTS,
        "baseline"    : BASELINE_LOAD,
    },

    # ── Scenario C : Solar panels, summer day ────────────────────────────
    "solar_summer_optimised": {
        "description" : "Home with 4 kWp solar PV — summer day (high generation), GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : SOLAR_GEN,
        "baseline"    : BASELINE_LOAD,
    },

    # ── Scenario D : Solar panels, winter day ────────────────────────────
    "solar_winter_optimised": {
        "description" : "Home with 4 kWp solar PV — winter day (~50 % generation), GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES),
        "prices"      : PRICE_TIERS,
        "solar_gen"   : _WINTER_SOLAR,
        "baseline"    : BASELINE_LOAD,
    },

    # ── Scenario E : High EV demand stress test ───────────────────────────
    "dual_ev_solar_optimised": {
        "description" : "Two EVs + solar — stress test for peak shaving, GA+MA optimised",
        "appliances"  : deepcopy(APPLIANCES) + [deepcopy(_SECOND_EV)],
        "prices"      : PRICE_TIERS,
        "solar_gen"   : SOLAR_GEN,
        "baseline"    : BASELINE_LOAD,
    },
}


# ════════════════════════════════════════════════════════════
#  SECTION 7 — HELPER FUNCTIONS
# ════════════════════════════════════════════════════════════

def get_scenario(name: str) -> dict:
    """
    Return a deep copy of a scenario by key so callers cannot mutate the original.

    Usage:
        sc = get_scenario("solar_summer_optimised")
    """
    if name not in SCENARIOS:
        available = ", ".join(SCENARIOS.keys())
        raise KeyError(f"Unknown scenario '{name}'. Available: {available}")
    return deepcopy(SCENARIOS[name])


def compute_load_profile(start_times: list[int],
                        appliances: list[dict] | None = None) -> list[float]:
    """
    Build a 24-slot load profile (kW) from a chromosome / schedule.

    Parameters
    ----------
    start_times : list[int]
        One start slot per appliance (the GA chromosome).
        Length must equal len(appliances).
    appliances  : list[dict], optional
        Defaults to the global APPLIANCES list.

    Returns
    -------
    list[float]  — 24 values, shiftable load only (excludes baseline).
    """
    if appliances is None:
        appliances = APPLIANCES

    # Updated: fail clearly instead of zip() silently dropping missing/extra genes.
    if len(start_times) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")
    # Updated: only valid integer hour slots can be used to build a daily profile.
    if any(isinstance(start, bool) or not isinstance(start, Integral)
           or not 0 <= start < NUM_SLOTS for start in start_times):
        raise ValueError("Start hours must be integers between 0 and 23.")

    profile = [0.0] * NUM_SLOTS
    for start, appl in zip(start_times, appliances):
        for t in range(start, min(start + appl["duration_slots"], NUM_SLOTS)):
            profile[t] += appl["power_kw"]
    return profile


def compute_energy_cost(start_times: list[int],
                        appliances: list[dict]  | None = None,
                        prices    : list[float] | None = None,
                        solar_gen : list[float] | None = None,
                        baseline  : list[float] | None = None) -> float:
    """
    Calculate the total electricity cost for a given schedule.

    Net grid draw per slot = baseline[t] + shiftable_load[t] - solar_gen[t]
    Cost = Σ  price[t] * max(net_draw[t], 0)        (no negative billing assumed)

    Parameters
    ----------
    start_times : list[int]   — chromosome (one gene per appliance)
    appliances  : list[dict]  — defaults to APPLIANCES
    prices      : list[float] — defaults to PRICE_TIERS
    solar_gen   : list[float] — defaults to SOLAR_GEN  (pass [0]*24 for no solar)
    baseline    : list[float] — defaults to BASELINE_LOAD

    Returns
    -------
    float — total cost in your chosen currency unit
    """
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
    """
    Return the maximum total load (kW) across all 24 slots.
    Useful for the visualisation team to report peak-shaving results.
    """
    if appliances is None:
        appliances = APPLIANCES
    if baseline is None:
        baseline = BASELINE_LOAD

    shiftable = compute_load_profile(start_times, appliances)
    return max(b + s for b, s in zip(baseline, shiftable))


def validate_schedule(start_times: list[int],
                    appliances: list[dict] | None = None) -> list[str]:
    """
    Check whether a schedule satisfies all hard constraints.

    Returns a list of violation messages (empty list = fully feasible).

    GA team: use this inside the fitness function.
    Each violation should be multiplied by PENALTY_WEIGHT before adding to cost.
    """
    if appliances is None:
        appliances = APPLIANCES

    # Updated: validation must not accept a partial schedule due to zip() truncation.
    if len(start_times) != len(appliances):
        raise ValueError("Provide exactly one start time per appliance.")
    # Updated: reject malformed genes before checking appliance time windows.
    if any(isinstance(start, bool) or not isinstance(start, Integral)
           or not 0 <= start < NUM_SLOTS for start in start_times):
        raise ValueError("Start hours must be integers between 0 and 23.")

    violations = []
    for i, (start, appl) in enumerate(zip(start_times, appliances)):
        end = start + appl["duration_slots"]

        # Constraint 1: start within allowed window
        if start < appl["earliest_start"]:
            violations.append(
                f"[{appl['name']}] starts at slot {start}, "
                f"before earliest_start={appl['earliest_start']}"
            )

        # Constraint 2: finish within allowed window; this also covers end-of-day overflow.
        if end > appl["latest_end"]:
            violations.append(
                f"[{appl['name']}] ends at slot {end}, "
                f"after latest_end={appl['latest_end']}"
            )

    return violations



# ════════════════════════════════════════════════════════════
#  SECTION 8 — QUICK SELF-TEST  (run this file directly)
# ════════════════════════════════════════════════════════════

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

