"""Offline evidence appraisal, using only course JSON; no OS observation."""
import json
from pathlib import Path

STAGES = ("irq", "claim", "offer", "runnable", "running", "read")
KEYS = ("epoch", "era", "subject", "generation", "request")


def records(contract, card):
    key = [contract[k] for k in KEYS]
    return [dict(key=key[:], stage=s, interval=t) for s, t in card["stages"].items()]


def assess(contract, rows):
    if set(contract) != set(KEYS) | {"budget"}:
        raise ValueError("contract fields")
    key = [contract[k] for k in KEYS]
    for v in (contract["epoch"], contract["era"], contract["subject"], contract["request"]):
        if type(v) is not str or not v:
            raise ValueError("identity")
    if type(contract["generation"]) is not int or contract["generation"] < 1:
        raise ValueError("generation")
    if type(contract["budget"]) is not int or contract["budget"] < 0:
        raise ValueError("budget")
    evidence = {}
    for r in rows:
        if set(r) != {"key", "stage", "interval"}:
            raise ValueError("record fields")
        if type(r["key"]) is not list or len(r["key"]) != len(key) or any(
                type(a) is not type(b) or a != b for a, b in zip(r["key"], key)):
            raise ValueError("identity mismatch")
        stage, window = r["stage"], r["interval"]
        if stage not in STAGES or stage in evidence:
            raise ValueError("stage")
        if (type(window) is not list or len(window) != 2 or
                any(type(t) is not int or t < 0 for t in window) or window[0] > window[1]):
            raise ValueError("window")
        evidence[stage] = window
    present = [s for s in STAGES if s in evidence]
    floors, ceilings = {}, {}
    floor = 0
    for s in present:
        floor = max(floor, evidence[s][0])
        if floor > evidence[s][1]:
            raise ValueError("infeasible chronology")
        floors[s] = floor
    ceiling = None
    for s in reversed(present):
        hi = evidence[s][1]
        ceiling = hi if ceiling is None else min(ceiling, hi)
        ceilings[s] = ceiling

    def gap(a, b):
        if a not in evidence or b not in evidence:
            return None
        return [max(0, floors[b] - ceilings[a]), ceilings[b] - floors[a]]

    total = gap("irq", "read")
    if total is None:
        state = "no_endpoints"
    elif total[1] <= contract["budget"]:
        state = "within"
    elif total[0] > contract["budget"]:
        state = "late"
    else:
        state = "straddles"
    return dict(total=total, state=state, absent=[s for s in STAGES if s not in evidence],
                adjacent={b: gap(a, b) for a, b in zip(STAGES, STAGES[1:])})


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    out = {}
    for card in data["cards"]:
        try:
            out[card["id"]] = assess(data["contract"], records(data["contract"], card))
        except ValueError as err:
            out[card["id"]] = {"rejected": str(err)}
    print(json.dumps(out, sort_keys=True))
