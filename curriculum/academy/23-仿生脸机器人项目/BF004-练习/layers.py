#!/usr/bin/env python3
"""Synthetic observer of an action. It can write no device state."""
from collections import Counter
from dataclasses import dataclass, replace
import json

@dataclass(frozen=True)
class Key:
    boot: str
    generation: int
    request: str
    channel: str

@dataclass(frozen=True)
class Record:
    key: Key
    step: str
    source: str
    t_ms: int
    value: str

CHAIN = (
    ("intent", "client", "semantic"),
    ("admission", "arbiter", "allowed"),
    ("delivery", "core", "queued"),
    ("axis", "encoder", "reached"),
    ("surface", "optical_reference", "reached"),
)

def evaluate(records, key, cutoff_ms=100):
    if cutoff_ms < 0:
        raise ValueError("invalid observation cutoff")
    same = [r for r in records if r.key == key and 0 <= r.t_ms <= cutoff_ms]
    count = Counter(r.step for r in same)
    evidence = {}
    last = -1
    for step, expected_source, expected_value in CHAIN:
        candidates = [r for r in same if r.step == step]
        if count[step] != 1:
            return dict(state="unconfirmed", boundary=step, supported=list(evidence))
        r = candidates[0]
        if r.source != expected_source or r.t_ms <= last:
            return dict(state="unconfirmed", boundary=step, supported=list(evidence))
        if r.value != expected_value:
            state = ("rejected" if (step,r.value)==("admission","denied") else
                     "contradicted" if step in ("axis","surface") and r.value=="missed" else
                     "unconfirmed")
            return dict(state=state, boundary=step, supported=list(evidence))
        evidence[step] = r
        last = r.t_ms
    return dict(state="completed_in_fixture", boundary=None, supported=list(evidence))

def witnesses():
    k = Key("run-a", 2, "R17", "lip-left")
    full = [Record(k, step, source, 10*i, value) for i,(step,source,value) in enumerate(CHAIN,1)]
    return k, {
        "full":full,
        "acceptance_only":full[:3],
        "stale_generation":[*full[:-1], replace(full[-1],key=replace(k,generation=1))],
        "same_time": [*full[:-1], replace(full[-1],t_ms=40)],
        "echo": [*full[:-1], replace(full[-1],source="encoder")],
        "denied": [full[0],replace(full[1],value="denied"),*full[2:]],
        "surface_miss":[*full[:-1], replace(full[-1],value="missed")],
        "late":[*full[:-1], replace(full[-1],t_ms=101)],
        "ambiguous_duplicate":[*full, replace(full[-1],value="missed")],
    }

if __name__ == "__main__":
    k, demo = witnesses()
    print(json.dumps({name:evaluate(rows,k) for name,rows in demo.items()},indent=2,sort_keys=True))
