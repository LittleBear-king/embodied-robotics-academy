"""Offline worksheet, no I/O except deterministic stdout."""
from itertools import product, groupby
import json

DATA = (None, (-2, -1), (0, 0), (-1, 1), (0, 2), (1, 1), (2, 3))
LABELS = ("on", "late", "mixed", "missing")

def analytic(rows):
    out = []
    runs = []
    for seq, bounds in enumerate(rows):
        if bounds is None:
            cls = "missing"
        else:
            lo, hi = bounds
            cls = "late" if lo > 0 else "on" if hi <= 0 else "mixed"
        out.append(cls)
        if cls == "late":
            if runs and runs[-1][1] + 1 == seq:
                start, _, old_lo, old_hi = runs.pop()
                runs.append((start, seq, max(old_lo, lo), max(old_hi, hi)))
            else:
                runs.append((seq, seq, lo, hi))
    return out, runs, [out.count(c) for c in LABELS]

def reference(rows):
    states = []
    for item in rows:
        if item is None:
            states.append("missing")
            continue
        outcomes = {tick > 0 for tick in range(item[0], item[1] + 1)}
        states.append({frozenset((True,)): "late",
                       frozenset((False,)): "on",
                       frozenset((False, True)): "mixed"}[frozenset(outcomes)])
    groups = []
    for flag, items in groupby(range(len(rows)), key=lambda j: states[j] == "late"):
        indexes = tuple(items)
        if flag:
            possible = product(*(range(rows[j][0], rows[j][1] + 1) for j in indexes))
            peaks = [max(v) for v in possible]
            groups.append((indexes[0], indexes[-1], min(peaks), max(peaks)))
    return states, groups, [sum(c == s for s in states) for c in LABELS]

def need(flag, details):
    if not flag:
        raise RuntimeError(details)

def main():
    anchors = [
        ((), ([], [], [0, 0, 0, 0])),
        (((0,0),), (["on"], [], [1,0,0,0])),
        (((0,2),), (["mixed"], [], [0,0,1,0])),
        ((None,), (["missing"], [], [0,0,0,1])),
        (((1,3),(2,2)), (["late","late"], [(0,1,2,3)], [0,2,0,0])),
        (((1,1),None,(2,2)), (["late","missing","late"], [(0,0,1,1),(2,2,2,2)], [0,2,0,1])),
        (((1,1),(-1,1),(2,3)), (["late","mixed","late"], [(0,0,1,1),(2,2,2,3)], [0,2,1,0])),
        (((1,1),(0,0),(2,3)), (["late","on","late"], [(0,0,1,1),(2,2,2,3)], [1,2,0,0])),
    ]
    for rows, expected in anchors:
        need(analytic(rows) == reference(rows) == expected, ("anchor",rows))
    count = 0
    for n in range(6):
        for rows in product(DATA, repeat=n):
            got = analytic(rows)
            need(got == reference(rows), ("grid", rows))
            need(sum(got[2]) == n, ("conservation", rows))
            count += 1
    rows = ((0,0), (1,3), (2,2), None, (-1,1), (2,3))
    print(json.dumps({"anchors": len(anchors), "enumerated": count,
                      "example": analytic(rows), "label_order": LABELS},
                     sort_keys=True))
if __name__ == "__main__":
    main()
