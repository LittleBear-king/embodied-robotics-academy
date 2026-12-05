"""Synthetic window and projection only; reads its adjacent lesson fixture."""
from collections import Counter
import json
from pathlib import Path

KINDS = {"protect","command","recovery","state"}

def endpoints(interval):
    if (not isinstance(interval,(list,tuple)) or len(interval) != 2 or
        any(type(x) is not int for x in interval) or interval[0] > interval[1]):
        raise ValueError("expected ordered integer closed interval")
    return tuple(interval)

def classify(event,anchor,window):
    c,d = endpoints(event)
    a,b = endpoints(anchor)
    w,z = endpoints(window)
    lo,hi = c-b,d-a
    inclusion = "outside" if hi < w or lo > z else (
        "certain" if w <= lo and hi <= z else "possible")
    order = "before" if hi < 0 else ("after" if lo > 0 else "not_strict")
    return [lo,hi],inclusion,order

def report(doc):
    anchor,window = doc["anchor"],doc["window"]
    endpoints(anchor["tick"])
    endpoints(window)
    seen, rows, exclusions = set(), [], Counter()
    for row in doc["entries"]:
        ident = row["id"]
        if not isinstance(ident,str) or not ident or ident in seen:
            raise ValueError("unique nonempty record identity required")
        seen.add(ident)
        if row["kind"] not in KINDS:
            exclusions["kind_out_of_scope"] += 1
        elif row["era"] != anchor["era"]:
            exclusions["different_era"] += 1
        elif row["clock"] != anchor["clock"]:
            exclusions["incomparable_clock"] += 1
        elif row["tick"] is None:
            exclusions["missing_event_time"] += 1
        else:
            span, membership, order = classify(row["tick"],anchor["tick"],window)
            if membership == "outside":
                exclusions["outside_window"] += 1
            else:
                rows.append({"alias":f"e{len(rows)+1}","kind": row["kind"],
                             "relative":span,"window":membership,"order":order})
    return {"window":window,"rows":rows,"excluded":dict(exclusions),
            "scope":"synthetic observations only; no causal finding"}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(report(fixture()),sort_keys=True,indent=2))
