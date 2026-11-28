# ============================================================
# data.py
# Smart Grid Energy Load Balancing — Data Only
#
# This module contains the raw project data and global constants.
# It can be imported independently by any project component.
# ============================================================

# ════════════════════════════════════════════════════════════
#  SECTION 1 — GLOBAL CONSTANTS
# ════════════════════════════════════════════════════════════

NUM_SLOTS        = 24       # number of time slots (1 slot = 1 hour, 00:00 → 23:00)
PEAK_THRESHOLD_KW = 8.0    # kW — grid demand above this triggers peak penalty
PENALTY_WEIGHT   = 1_000   # large multiplier applied by GA for constraint violations


# ════════════════════════════════════════════════════════════
#  SECTION 2 — APPLIANCE PROFILES
# ════════════════════════════════════════════════════════════
#
#  Each appliance is a dict with the following keys:
#
#  name            (str)   Human-readable label
#  power_kw        (float) Average power draw while running, in kilowatts
#  duration_slots  (int)   Number of consecutive 1-hour slots needed
#  interruptible   (bool)  True  → cycle can be paused/split across slots
#                          False → must run as one unbroken block
#  earliest_start  (int)   First allowed slot index  (0 = midnight, 8 = 08:00 …)
#  latest_end      (int)   The appliance must FINISH by this slot index
#                          (exclusive upper bound, so 20 means done by 20:00)
#
#  CHROMOSOME ENCODING NOTE (for GA team):
#  Each gene  =  start_slot  for the corresponding appliance in this list.
#  Gene index i  →  APPLIANCES[i]
#  Valid range for gene i:  earliest_start[i]  ..  latest_end[i] - duration_slots[i]
# ────────────────────────────────────────────────────────────

APPLIANCES = [
    {
        "name"           : "Washing Machine",
        "power_kw"       : 2.0,
        "duration_slots" : 2,
        "interruptible"  : False,   # full cycle — cannot be split
        "earliest_start" : 8,       # 08:00
        "latest_end"     : 20,      # must finish by 20:00
    },
    {
        "name"           : "EV Charger",
        "power_kw"       : 7.4,
        "duration_slots" : 4,
        "interruptible"  : True,    # can pause between slots if needed
        "earliest_start" : 18,      # 18:00 (owner arrives home)
        "latest_end"     : 24,      # fully charged by midnight
    },
    {
        "name"           : "HVAC System",
        "power_kw"       : 3.5,
        "duration_slots" : 6,
        "interruptible"  : True,
        "earliest_start" : 6,       # 06:00
        "latest_end"     : 22,      # 22:00
    },
    {
        "name"           : "Dishwasher",
        "power_kw"       : 1.8,
        "duration_slots" : 2,
        "interruptible"  : False,
        "earliest_start" : 7,       # 07:00 (after breakfast)
        "latest_end"     : 23,      # 23:00
    },
    {
        "name"           : "Water Heater",
        "power_kw"       : 2.5,
        "duration_slots" : 1,
        "interruptible"  : False,
        "earliest_start" : 5,       # 05:00 (before morning shower)
        "latest_end"     : 9,       # done by 09:00
    },
    {
        "name"           : "Cloth Dryer",
        "power_kw"       : 3.0,
        "duration_slots" : 2,
        "interruptible"  : False,
        "earliest_start" : 8,
        "latest_end"     : 20,
    },
    {
        "name"           : "Pool Pump",
        "power_kw"       : 1.1,
        "duration_slots" : 3,
        "interruptible"  : True,
        "earliest_start" : 9,       # best run during solar peak hours
        "latest_end"     : 17,
    },
]


# ════════════════════════════════════════════════════════════
#  SECTION 3 — DYNAMIC TIME-OF-USE PRICING
# ════════════════════════════════════════════════════════════
#
#  24 values — one per slot (index 0 = 00:00–01:00, index 23 = 23:00–24:00)
#  Unit: cost per kWh  (scale to your local currency; values below use £/$ cents)
#
#  Pricing bands used:
#   Off-peak   : 0.05  (midnight → early morning)
#   Mid-peak   : 0.12–0.20
#   Peak       : 0.25–0.30  (evening 18:00–21:00)
# ────────────────────────────────────────────────────────────

PRICE_TIERS = [
    # Slot : Time      Price
    0.05,   # 00:00   Off-peak
    0.05,   # 01:00
    0.05,   # 02:00
    0.05,   # 03:00
    0.08,   # 04:00   Pre-dawn
    0.08,   # 05:00
    0.12,   # 06:00   Morning ramp
    0.15,   # 07:00
    0.18,   # 08:00
    0.20,   # 09:00   Mid-morning peak
    0.22,   # 10:00
    0.22,   # 11:00
    0.20,   # 12:00   Solar offset — slight dip
    0.18,   # 13:00
    0.18,   # 14:00
    0.20,   # 15:00   Afternoon ramp
    0.25,   # 16:00
    0.28,   # 17:00
    0.30,   # 18:00   ★ PEAK (most expensive)
    0.30,   # 19:00   ★ PEAK
    0.28,   # 20:00   Wind-down
    0.22,   # 21:00
    0.15,   # 22:00
    0.10,   # 23:00
]

assert len(PRICE_TIERS) == NUM_SLOTS, "PRICE_TIERS must have exactly 24 values"


# ════════════════════════════════════════════════════════════
#  SECTION 4 — SOLAR GENERATION PROFILE  (kW per slot)
# ════════════════════════════════════════════════════════════
#
#  Represents output of a typical residential PV system (~4 kWp).
#  MA team: use this to bias appliance shifts toward slots where
#           solar surplus reduces net grid draw and effective cost.
#
#  Net effective cost per slot = PRICE_TIERS[t] * max(load - SOLAR_GEN[t], 0)
# ────────────────────────────────────────────────────────────

SOLAR_GEN = [
    # Slot : Time      kW
    0.0,    # 00:00   Night
    0.0,    # 01:00
    0.0,    # 02:00
    0.0,    # 03:00
    0.0,    # 04:00
    0.0,    # 05:00
    0.1,    # 06:00   Dawn — panels wake up
    0.4,    # 07:00
    1.0,    # 08:00
    2.0,    # 09:00
    2.8,    # 10:00
    3.4,    # 11:00
    3.8,    # 12:00   ★ Solar peak
    3.5,    # 13:00
    3.0,    # 14:00
    2.0,    # 15:00
    1.0,    # 16:00
    0.3,    # 17:00
    0.0,    # 18:00   Sunset
    0.0,    # 19:00
    0.0,    # 20:00
    0.0,    # 21:00
    0.0,    # 22:00
    0.0,    # 23:00
]

assert len(SOLAR_GEN) == NUM_SLOTS, "SOLAR_GEN must have exactly 24 values"


# ════════════════════════════════════════════════════════════
#  SECTION 5 — BASELINE (non-shiftable) LOAD  (kW per slot)
# ════════════════════════════════════════════════════════════
#
#  Always-on devices: refrigerator, lighting, router, standby electronics…
#  Visualisation team: add this to the scheduled appliance load to get
#  the TOTAL household demand curve.
# ────────────────────────────────────────────────────────────

BASELINE_LOAD = [
    # Slot : Time      kW
    0.5,    # 00:00
    0.5,    # 01:00
    0.5,    # 02:00
    0.5,    # 03:00
    0.5,    # 04:00
    0.6,    # 05:00   Someone wakes early
    0.8,    # 06:00
    1.0,    # 07:00   Morning activity
    1.0,    # 08:00
    0.9,    # 09:00
    0.8,    # 10:00
    0.8,    # 11:00
    0.8,    # 12:00
    0.8,    # 13:00
    0.9,    # 14:00
    1.0,    # 15:00
    1.1,    # 16:00
    1.3,    # 17:00   Family arrives home
    1.5,    # 18:00
    1.6,    # 19:00   ★ Baseline peak (cooking, TV, lighting)
    1.4,    # 20:00
    1.1,    # 21:00
    0.8,    # 22:00
    0.6,    # 23:00
]

assert len(BASELINE_LOAD) == NUM_SLOTS, "BASELINE_LOAD must have exactly 24 values"

