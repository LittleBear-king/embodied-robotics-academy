"""Fictional state-interval ledger. No process or system inputs."""
import argparse
import json
from collections import Counter
from itertools import product

CLAIMS_A = ((0,2,"ready"),(2,4,"running"),(4,5,"blocked"),
            (5,9,"ready"),(9,11,"running"))
CLAIMS_B = ((0,1,"ready"),(1,3,"running"),(3,5,"blocked"),
            (5,6,"ready"),(6,8,"running"),(8,11,"blocked"))
KNOWN = ("running", "ready", "blocked")
EVIDENCE = KNOWN + ("unknown-gap", "unknown-conflict")


def raster(width, claims):
    cover = [set() for _ in range(width)]
    for first, last, label in claims:
        if not 0 <= first < last <= width or label not in KNOWN:
            raise ValueError("invalid bounded claim")
        for i in range(first, last):
            cover[i].add(label)
    return tuple(next(iter(k)) if len(k)==1 else "unknown-conflict" if k else "unknown-gap"
                 for k in cover)


def ready_delays(states, left_witness=True):
    delays, incomplete = [], []
    index = 0
    while index < len(states):
        if states[index] != "ready":
            index += 1
            continue
        first = index
        while index < len(states) and states[index] == "ready":
            index += 1
        start = left_witness if first == 0 else states[first-1] in ("running","blocked")
        finish = index < len(states) and states[index] == "running"
        (delays if start and finish else incomplete).append(index-first)
    return delays, incomplete


def summarize(states, left_witness=True):
    counter = Counter(states)
    unknown = counter["unknown-gap"] + counter["unknown-conflict"]
    delays, incomplete = ready_delays(states, left_witness)
    return {"length": len(states), "mass": {k: counter[k] for k in EVIDENCE},
            "finished_delays": delays, "incomplete_ready_lengths": incomplete,
            "ready_bounds": [counter["ready"],counter["ready"]+unknown],
            "running_bounds": [counter["running"],counter["running"]+unknown]}


def require(ok, label):
    if not ok:
        raise SystemExit(label)


def report():
    a, b = raster(12, CLAIMS_A), raster(12, CLAIMS_B)
    aa, bb = summarize(a), summarize(b)
    require([list(v["mass"].values()) for v in (aa,bb)] == [[4,6,1,1,0],[4,2,5,1,0]],
            "timeline conservation")
    require(aa["finished_delays"] == [2,4] and bb["finished_delays"] == [1,1],
            "matched ready episodes")
    require(aa["ready_bounds"] == [6,7] and bb["ready_bounds"] == [2,3]
            and aa["running_bounds"] == bb["running_bounds"] == [4,5], "bounds")
    require(ready_delays(a,False)==([4],[2]), "left censor")
    require(raster(4,((0,3,"ready"),(2,4,"running")))==
            ("ready","ready","unknown-conflict","running"), "conflict")
    try:
        raster(4, ((0,5,"ready"),))
    except ValueError:
        pass
    else:
        raise SystemExit("out of window accepted")
    possible = tuple((x,y,s) for x in range(4) for y in range(x+1,5) for s in KNOWN)
    grid = 0
    for left,right in product(possible,repeat=2):
        expected = []
        for slot in range(4):
            first, second = (q[2] if slot in range(q[0],q[1]) else None for q in (left,right))
            expected.append(first or second or "unknown-gap" if first==second or None in (first,second)
                            else "unknown-conflict")
        require(raster(4,(left,right))==tuple(expected), "grid")
        grid += 1
    require(grid == 900,"grid total")
    return {"A":aa,"B":bb,"grid":grid,"groups":7}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
