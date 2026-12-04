"""Paper decision rule. Its outputs never authorize equipment use."""
from dataclasses import dataclass

RULE = "paper-1"
LIMITS = {"a": (2, 8), "b": (2, 8)}

@dataclass(frozen=True)
class Receipt:
    unit: str
    config: str
    rule: str
    metric: str
    low: int
    high: int

def assess(unit, config, receipts):
    if not unit or config != "x":
        return "invalid"
    selected = {}
    for r in receipts:
        if (r.unit, r.config, r.rule) != (unit, config, RULE):
            continue
        if (r.metric not in LIMITS or type(r.low) is not int
            or type(r.high) is not int or r.low > r.high):
            return "invalid"
        if r.metric in selected and selected[r.metric] != r:
            return "invalid"
        selected[r.metric] = r
    if any(r.high < LIMITS[m][0] or r.low > LIMITS[m][1]
           for m,r in selected.items()):
        return "reject"
    if len(selected) == len(LIMITS) and all(
        LIMITS[m][0] <= r.low <= r.high <= LIMITS[m][1]
        for m,r in selected.items()
    ):
        return "review"
    return "hold"
