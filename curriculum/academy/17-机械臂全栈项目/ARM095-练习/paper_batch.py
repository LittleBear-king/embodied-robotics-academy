"""Finite paper acceptance. No real assets, devices, interfaces, or services."""
from fractions import Fraction

SCENES = frozenset(("left", "center", "right"))
TOL = {"A": (-3, 3), "B": (-5, 5)}
BASE = {
    "A": {"left": (1, 2), "center": (0, 1), "right": (-2, -1)},
    "B": {"left": (3, 4), "center": (1, 2), "right": (-1, 0)}
}
AFTER = {
    "A": {"left": (4, 5), "center": (0, 1), "right": (-2, -1)},
    "B": {"left": (3, 4), "center": (1, 2), "right": (-1, 0)}
}

def interval(limits):
    lo, hi = limits
    if any(type(x) not in (int, Fraction) for x in (lo, hi)) or lo > hi:
        raise ValueError("invalid exact interval")
    return lo, hi

def verdict(observation, limits):
    a,b = interval(limits)
    if observation is None:
        return "unknown"
    lo,hi = interval(observation)
    if a <= lo and hi <= b:
        return "pass"
    if hi < a or b < lo:
        return "fail"
    return "unknown"

def difference(a, b):
    if a is None or b is None:
        return None
    al, ah = interval(a)
    bl, bh = interval(b)
    return al-bh, ah-bl

def overall(values):
    values = tuple(values)
    if not values or not set(values) <= {"pass","fail","unknown"}:
        raise ValueError("bad required verdict list")
    if "fail" in values:
        return "fail"
    if "unknown" in values:
        return "unknown"
    return "pass"

def per_scene(rows, limits):
    if set(rows) - SCENES:
        raise ValueError("unknown scene")
    return {scene:verdict(rows.get(scene),limits) for scene in sorted(SCENES)}

def compare(a,b,limit=(-2,2)):
    if (set(a) | set(b)) - SCENES:
        raise ValueError("unknown scene")
    return {scene:verdict(difference(a.get(scene),b.get(scene)),limit)
            for scene in sorted(SCENES)}

def exchange(donor, recipient, kit, bound_identity, qualified_cal,
             recorded_after, base_recipient):
    """Conservative paper result, never an instruction to install or move."""
    if (donor,recipient,kit) not in {("A","B","kb"),("B","A","ka")}:
        return "no-rule", None, None
    if bound_identity is not True or qualified_cal is not True:
        return "evidence-open", None, None
    fit = overall(per_scene(recorded_after,TOL[recipient]).values())
    same = overall(compare(recorded_after,base_recipient).values())
    return overall((fit,same)), fit, same

if __name__ == "__main__":
    print({name:per_scene(BASE[name], TOL[name]) for name in ("A","B")})
    print(compare(BASE["A"],BASE["B"]))
    print(exchange("A","B","kb",True,True,AFTER["B"],BASE["B"]))
    print(exchange("B","A","ka",True,True,AFTER["A"],BASE["A"]))
