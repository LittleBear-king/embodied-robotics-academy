"""MB097 paper task comparisons only; all numbers are fictional."""
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

CONTRASTS = {
 "algorithm_low": (-1,0,1,0), "algorithm_high": (0,-1,0,1),
 "budget_reference": (-1,1,0,0), "budget_candidate": (0,0,-1,1),
 "interaction": (1,-1,-1,1), "package": (-1,0,0,1),
 "algorithm_equal": (-1,-1,1,1), "budget_equal": (-1,1,-1,1),
}

def classify(observation, budget):
    outcome, ticks = observation
    if outcome == "missing":
        if ticks is not None:
            raise ValueError("missing record must have null time")
        return None, "unknown"
    if outcome not in ("valid", "invalid") or type(ticks) is not int or ticks < 0:
        raise ValueError("invalid paper outcome")
    if ticks > budget:
        return 0, "over_budget"
    if outcome == "invalid":
        return 0, "invalid_output"
    return 1, "success"

def contrasts(rows):
    if not rows or any(len(row) != 4 or any(v not in (None,0,1) for v in row) for row in rows):
        raise ValueError("need four slots per nonempty task block")
    result = {}
    for name, coef in CONTRASTS.items():
        lo = hi = 0
        for row in rows:
            for v,k in zip(row,coef):
                if v is None:
                    lo += min(0,k)
                    hi += max(0,k)
                else:
                    lo += v*k
                    hi += v*k
        scale = 2 if name.endswith("_equal") else 1
        result[name] = [str(Fraction(x,len(rows)*scale)) for x in (lo,hi)]
    return result

def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate planned identity or field")
        result[key] = value
    return result

def report(doc):
    b = doc["budgets"]
    if len(b) != 2 or any(type(x) is not int or x <= 0 for x in b) or b[0] >= b[1]:
        raise ValueError("low and high budgets required")
    rows, labels = [], [Counter() for _ in range(4)]
    unknown = []
    for ident, slots in doc["cards"].items():
        if not ident or len(slots) != 4:
            raise ValueError("missing task identity or planned slot")
        row = []
        for position, (slot,budget) in enumerate(zip(slots,b*2)):
            value, tag = classify(slot,budget)
            row.append(value)
            labels[position][tag] += 1
            if value is None:
                unknown.append([ident,position])
        rows.append(row)
    return {"planned":len(rows),"labels":[dict(c) for c in labels],
            "unknown":sorted(unknown),"effects":contrasts(rows)}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"),
                      object_pairs_hook=unique_object)

if __name__ == "__main__":
    print(json.dumps(report(fixture()),sort_keys=True,ensure_ascii=False,indent=2))
