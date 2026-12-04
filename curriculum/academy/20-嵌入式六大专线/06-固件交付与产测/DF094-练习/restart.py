"""Offline review gate over fictional evidence; does not implement firmware."""
from dataclasses import dataclass

CONTEXT=("duck-paper","retry","first","classroom-v1")
PHASES=("recovered","identity","config","function")

@dataclass(frozen=True)
class Witness:
    unit: str
    attempt: str
    parent: str
    config: str
    phase: str
    stamp: int
    result: str

def validate(cutover, witnesses):
    if type(cutover) is not int or cutover < 0:
        return "invalid"
    active = {}
    for r in witnesses:
        if (r.unit,r.attempt,r.parent,r.config) != CONTEXT:
            continue
        if (r.phase not in PHASES or r.result not in ("ok","bad")
            or type(r.stamp) is not int or r.stamp < 0):
            return "invalid"
        if r.stamp <= cutover:
            continue
        if r.phase in active and active[r.phase] != r:
            return "invalid"
        active[r.phase]=r
    recovered=active.get("recovered")
    if recovered is None:
        return "pending"
    if recovered.result == "bad":
        return "failed"
    post=[active[p] for p in PHASES[1:] if p in active and
          active[p].stamp > recovered.stamp]
    if any(r.result=="bad" for r in post):
        return "failed"
    return "review" if len(post)==3 else "pending"
