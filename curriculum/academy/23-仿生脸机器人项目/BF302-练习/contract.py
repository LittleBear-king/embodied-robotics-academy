"""Offline reference contract. No transport, hardware, ROS or non-stdlib imports."""
import json
import math
from dataclasses import dataclass
from pathlib import Path

KEYS = set("schema id kind side frame unit value epoch issued until".split())
# Synthetic measured calibration knots: surface mm vs LOCAL drive degrees.
MAPS = {"link_A": ((-3, 30), (0, 12), (3, -6)),
        "tendon_B": ((-2, -15), (0, -5), (1, 4), (2.5, 22))}
class Reject(ValueError):
    pass

def fail(reason):
    raise Reject(reason)

def finite(x):
    return type(x) in (int, float) and -10**12 <= x <= 10**12 and math.isfinite(x)

def interp(x, knots):
    if not knots[0][0] <= x <= knots[-1][0]:
        fail("out_of_domain")
    for (a,b),(c,d) in zip(knots, knots[1:]):
        if a <= x <= c:
            return b + (x-a)*(d-b)/(c-a)
    fail("out_of_domain")

@dataclass(frozen=True)
class Plan:
    ref: str
    local_degrees: float
    version: str

def prepare(p, m, now, epoch="sim-A"):
    if type(p) != dict or set(p) != KEYS: fail("fields")
    if type(p["schema"]) != int or p["schema"] != 1: fail("schema")
    if type(p["id"]) != str or not (0 < len(p["id"]) <= 64): fail("id")
    if p["kind"] != "mouth_corner_rise" or p["side"] != "left": fail("unsupported")
    if p["frame"] != "head_neutral" or p["unit"] != "mm": fail("coordinates")
    if not finite(p["value"]): fail("number")
    if epoch != p["epoch"]: fail("epoch")
    if any(type(p[k]) != int for k in ("issued","until")): fail("time_type")
    if not p["issued"] <= now < p["until"]: fail("time_window")
    if m not in MAPS: fail("map_unknown")
    return Plan(p["id"], interp(p["value"], MAPS[m]), m)

def batch(requests, m, start, end, active_map, epoch="sim-A"):
    # Returns ALL validated plans privately, or NONE; it never commits anything.
    try:
        if end < start: fail("clock_reversed")
        if not requests: fail("empty")
        prepared = tuple(prepare(p,m,start,epoch) for p in requests)
        if len({v.ref for v in prepared}) != len(prepared): fail("duplicate")
        if active_map != m: fail("map_changed")
        for p in requests:
            if end >= p["until"]: fail("expired_at_handoff")
        return "planned", prepared
    except Reject as e:
        return str(e), ()

def load():
    return json.loads(Path(__file__).with_name("intent.json").read_text())

if __name__ == "__main__":
    p=load()
    for m in MAPS:
        reason, plans=batch([p],m,108,112,m)
        print(json.dumps({"case":m,"state":reason,"plans":[vars(x) for x in plans]},sort_keys=True))
