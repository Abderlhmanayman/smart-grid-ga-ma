NUM_SLOTS        = 24       # number of time slots (1 slot = 1 hour, 00:00 → 23:00)
PEAK_THRESHOLD_KW = 8.0    # kW — grid demand above this triggers peak penalty
WINDOW_PENALTY      = 100      # penalty per window violation
W_COST              = 0.5       # وزن الـcost في الـfitness
W_PEAK              = 0.5       # وزن الـpeak في الـfitness
GRID_CO2_KG_PER_KWH = 0.19323  # grid emission factor


APPLIANCES = [
    {
        "name"           : "Washing Machine",
        "power_kw"       : 2.0,
        "duration_slots" : 2,
        "interruptible"  : False, # cannot be stopped
        "earliest_start" : 8,
        "latest_end"     : 20,
        "default_start"  : 9,
    },
    {
        "name"           : "EV Charger",
        "power_kw"       : 7.4,
        "duration_slots" : 4,
        "interruptible"  : True,
        "earliest_start" : 18,
        "latest_end"     : 24,
        "default_start"  : 20,
    },
    {
        "name"           : "HVAC System",
        "power_kw"       : 3.5,
        "duration_slots" : 6,
        "interruptible"  : True,
        "earliest_start" : 6,
        "latest_end"     : 22,
        "default_start"  : 7,
    },
    {
        "name"           : "Dishwasher",
        "power_kw"       : 1.8,
        "duration_slots" : 2,
        "interruptible"  : False,
        "earliest_start" : 7,
        "latest_end"     : 23,
        "default_start"  : 8,
    },
    {
        "name"           : "Water Heater",
        "power_kw"       : 2.5,
        "duration_slots" : 1,
        "interruptible"  : False,
        "earliest_start" : 5,
        "latest_end"     : 9,
        "default_start"  : 6,
    },
    {
        "name"           : "Cloth Dryer",
        "power_kw"       : 3.0,
        "duration_slots" : 2,
        "interruptible"  : False,
        "earliest_start" : 8,
        "latest_end"     : 20,
        "default_start"  : 10,
    },
    {
        "name"           : "Pool Pump",
        "power_kw"       : 1.1,
        "duration_slots" : 3,
        "interruptible"  : True,
        "earliest_start" : 9,
        "latest_end"     : 17,
        "default_start"  : 10,
    },
]

PRICE_TIERS = [
    # Slot : Time
    0.05,   # 00:00
    0.05,   # 01:00
    0.05,   # 02:00
    0.05,   # 03:00
    0.08,   # 04:00
    0.08,   # 05:00
    0.12,   # 06:00
    0.15,   # 07:00
    0.18,   # 08:00
    0.20,   # 09:00
    0.22,   # 10:00
    0.22,   # 11:00
    0.20,   # 12:00
    0.18,   # 13:00
    0.18,   # 14:00
    0.20,   # 15:00
    0.25,   # 16:00
    0.28,   # 17:00
    0.30,   # 18:00
    0.30,   # 19:00
    0.28,   # 20:00
    0.22,   # 21:00
    0.15,   # 22:00
    0.10,   # 23:00
]

assert len(PRICE_TIERS) == NUM_SLOTS, "PRICE_TIERS must have exactly 24 values"

SOLAR_GEN = [
    # Slot : Time
    0.0,    # 00:00
    0.0,    # 01:00
    0.0,    # 02:00
    0.0,    # 03:00
    0.0,    # 04:00
    0.0,    # 05:00
    0.1,    # 06:00
    0.4,    # 07:00
    1.0,    # 08:00
    2.0,    # 09:00
    2.8,    # 10:00
    3.4,    # 11:00
    3.8,    # 12:00
    3.5,    # 13:00
    3.0,    # 14:00
    2.0,    # 15:00
    1.0,    # 16:00
    0.3,    # 17:00
    0.0,    # 18:00
    0.0,    # 19:00
    0.0,    # 20:00
    0.0,    # 21:00
    0.0,    # 22:00
    0.0,    # 23:00
]

assert len(SOLAR_GEN) == NUM_SLOTS, "SOLAR_GEN must have exactly 24 values"

BASELINE_LOAD = [
    # Slot : Time
    0.5,    # 00:00
    0.5,    # 01:00
    0.5,    # 02:00
    0.5,    # 03:00
    0.5,    # 04:00
    0.6,    # 05:00
    0.8,    # 06:00
    1.0,    # 07:00
    1.0,    # 08:00
    0.9,    # 09:00
    0.8,    # 10:00
    0.8,    # 11:00
    0.8,    # 12:00
    0.8,    # 13:00
    0.9,    # 14:00
    1.0,    # 15:00
    1.1,    # 16:00
    1.3,    # 17:00
    1.5,    # 18:00
    1.6,    # 19:00
    1.4,    # 20:00
    1.1,    # 21:00
    0.8,    # 22:00
    0.6,    # 23:00
]

assert len(BASELINE_LOAD) == NUM_SLOTS, "BASELINE_LOAD must have exactly 24 values"

