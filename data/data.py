
NUM_SLOTS = 24  # One-hour slots: index 0 = 00:00, ..., index 23 = 23:00

# Grid-import peak target used by the appliance-slot heuristic.
PEAK_THRESHOLD_KW = 9.0

# Fitness configuration
WINDOW_PENALTY = 100.0
PEAK_PENALTY = 100.0
W_COST = 0.5
W_PEAK = 0.5

# Retained from the existing project configuration. Cite the source for this
# factor in the report, or replace it with a documented factor for your region.
GRID_CO2_KG_PER_KWH = 0.19323


# Nine appliances (within the 8–12 appliance range in the project plan).
# Each schedule gene represents the appliance's selected start hour.
APPLIANCES = [
    {
        "name": "Refrigerator",
        "power_kw": 0.18,
        "duration_slots": 24,
        "interruptible": False,
        "earliest_start": 0,
        "latest_end": 24,
        "default_start": 0,
    },
    {
        "name": "Washing Machine",
        "power_kw": 2.0,
        "duration_slots": 2,
        "interruptible": False,
        "earliest_start": 7,
        "latest_end": 22,
        "default_start": 18,
    },
    {
        "name": "Dishwasher",
        "power_kw": 1.5,
        "duration_slots": 2,
        "interruptible": False,
        "earliest_start": 8,
        "latest_end": 23,
        "default_start": 19,
    },
    {
        "name": "Clothes Dryer",
        "power_kw": 2.8,
        "duration_slots": 2,
        "interruptible": False,
        "earliest_start": 8,
        "latest_end": 23,
        "default_start": 19,
    },
    {
        "name": "EV Charger",
        "power_kw": 7.2,
        "duration_slots": 4,
        "interruptible": True,
        "earliest_start": 8,
        "latest_end": 23,
        "default_start": 18,
    },
    {
        "name": "HVAC System",
        "power_kw": 3.0,
        "duration_slots": 4,
        "interruptible": True,
        "earliest_start": 9,
        "latest_end": 22,
        "default_start": 16,
    },
    {
        "name": "Water Heater",
        "power_kw": 2.0,
        "duration_slots": 1,
        "interruptible": False,
        "earliest_start": 5,
        "latest_end": 21,
        "default_start": 18,
    },
    {
        "name": "Pool Pump",
        "power_kw": 1.0,
        "duration_slots": 3,
        "interruptible": True,
        "earliest_start": 8,
        "latest_end": 20,
        "default_start": 17,
    },
    {
        "name": "Electric Oven",
        "power_kw": 2.2,
        "duration_slots": 1,
        "interruptible": False,
        "earliest_start": 10,
        "latest_end": 21,
        "default_start": 19,
    },
]


# Four illustrative time-of-use price levels (relative price units/kWh; not an official tariff):
# off-peak = 0.08, solar-surplus = 0.10, standard = 0.15, peak = 0.40.
# The 10:00–15:00 solar-surplus period is cheaper to encourage PV self-consumption.
PRICE_TIERS = [
    0.08, 0.08, 0.08, 0.08, 0.08, 0.08,  # 00:00–05:00 off-peak
    0.15, 0.15, 0.15, 0.15,              # 06:00–09:00 standard
    0.10, 0.10, 0.10, 0.10, 0.10, 0.10,  # 10:00–15:00 solar-surplus
    0.15,                                # 16:00 standard
    0.40, 0.40, 0.40, 0.40, 0.40,        # 17:00–21:00 peak
    0.08, 0.08,                          # 22:00–23:00 off-peak
]


# Illustrative 4 kWp PV generation profile (kW): zero overnight, peak at noon.
SOLAR_GEN = [
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    0.2, 0.6, 1.3, 2.4,
    3.3, 3.8, 4.0, 3.8, 3.2,
    2.2, 1.1, 0.3,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
]


# Non-shiftable household load (kW), excluding the refrigerator above
# and excluding all shiftable appliances listed in APPLIANCES.
BASELINE_LOAD = [
    0.55, 0.50, 0.48, 0.48, 0.50, 0.60,
    0.75, 0.95, 1.05, 1.10,
    1.00, 0.95, 0.90, 0.92, 1.00,
    1.15, 1.40, 1.70,
    1.95, 2.10, 1.95, 1.55, 1.05, 0.75,
]


# Basic consistency checks
assert len(PRICE_TIERS) == NUM_SLOTS, "PRICE_TIERS must contain 24 values"
assert len(SOLAR_GEN) == NUM_SLOTS, "SOLAR_GEN must contain 24 values"
assert len(BASELINE_LOAD) == NUM_SLOTS, "BASELINE_LOAD must contain 24 values"
assert 8 <= len(APPLIANCES) <= 12, "Project requires 8–12 appliance profiles"

for appliance in APPLIANCES:
    assert appliance["duration_slots"] > 0
    assert 0 <= appliance["earliest_start"] < appliance["latest_end"] <= NUM_SLOTS
    assert appliance["latest_end"] - appliance["earliest_start"] >= appliance["duration_slots"]
    assert appliance["power_kw"] > 0
