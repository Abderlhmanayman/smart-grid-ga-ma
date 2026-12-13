"""Validated adapter for the original optimization engines."""
import math
from copy import deepcopy
from time import perf_counter
from src.fitness import evaluate, baseline_schedule
from src.models import build_appliance_schedule
from src.ga import run_ga
from src.ma import run_ma


def enabled_appliances(rows):
    """Only enabled rows enter the original model; never mutate editor rows."""
    if len(rows) > 20:
        raise ValueError('Use at most 20 appliance profiles.')
    selected = []
    for row in rows:
        if not isinstance(row.get('enabled'), bool):
            raise ValueError('Each appliance must have a valid Enabled checkbox.')
        if row['enabled']:
            selected.append({k: deepcopy(v) for k, v in row.items() if k != 'enabled'})
    return selected


def execution_plan(s, params, algorithms):
    """Skip evolution when no start time is variable; guard one-gene crossover."""
    effective = dict(params)
    requested = list(algorithms)
    appliances = s['appliances']
    if not requested:
        return [], effective, 'Baseline only selected.'
    if not appliances:
        return [], effective, 'No appliances enabled. Only fixed household load and solar are evaluated; GA and MA are skipped.'
    if all(a['earliest_start'] == a['latest_end'] - a['duration_slots'] for a in appliances):
        return [], effective, 'All enabled appliances have fixed start times. GA and MA are skipped.'
    if len(appliances) == 1:
        effective['crossover_probability'] = 0.0
        return requested, effective, 'One appliance enabled: one-point crossover is disabled (one gene); other GA/MA operations remain active.'
    return requested, effective, ''


def validate(s):
    if len(s['appliances']) > 20:
        raise ValueError('Use at most 20 enabled appliances.')
    names = set()
    for a in s['appliances']:
        name = a['name']
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError('Appliance names must be nonempty and unique.')
        names.add(name)
        if not math.isfinite(a['power_kw']) or a['power_kw'] <= 0:
            raise ValueError(f'{name}: power must be positive and finite.')
        d, lo, hi, start = (a[k] for k in ('duration_slots','earliest_start','latest_end','default_start'))
        if not all(math.isfinite(v) and int(v)==v for v in (d,lo,hi,start)) or not (1<=d<=24 and 0<=lo<=start<=hi-d and hi<=24):
            raise ValueError(f'{name}: invalid duration, window or baseline start.')
        if not isinstance(a['interruptible'], bool):
            raise ValueError(f'{name}: select a cycle type.')
        for k in ('duration_slots','earliest_start','latest_end','default_start'):
            a[k] = int(a[k])
    for k in ('prices','solar_gen','baseline'):
        if len(s[k]) != 24 or any(not math.isfinite(v) or v<0 for v in s[k]):
            raise ValueError(f'{k}: provide 24 finite nonnegative values.')
    return s


def dispatch(schedule, s):
    load = [0.0]*24
    rows = []
    for start,a in zip(schedule,s['appliances']):
        mask = build_appliance_schedule(start,a,load,s['prices'],s['solar_gen'],s['baseline'])
        for h,on in enumerate(mask):
            if on: load[h] += a['power_kw']
        rows.append(mask)
    return rows


def run(s, params, seed, algorithms):
    validate(s)
    algorithms, params, _ = execution_plan(s, params, algorithms)
    starts = baseline_schedule(s)
    ref = evaluate(starts,s)
    out = {'Baseline': dict(schedule=starts, metrics=evaluate(starts,s,ref), seconds=0, history=None)}
    for name in algorithms:
        t = perf_counter()
        schedule, history = {'GA':run_ga,'MA':run_ma}[name](s,params,seed)
        elapsed = perf_counter()-t
        out[name] = dict(schedule=schedule, metrics=evaluate(schedule,s,ref), seconds=elapsed,history=history)
    return out
