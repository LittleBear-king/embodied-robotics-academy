"""Finite synthetic planned-occurrence latency; no tracing or live measurement."""
import json
from pathlib import Path

def _nat(x):
    return type(x) is int and x >= 0

def _span(x):
    return isinstance(x, (list,tuple)) and len(x) == 2 and all(_nat(i) for i in x) and x[0] <= x[1]

def _name(x):
    return isinstance(x,str) and bool(x.strip())

def rank(size, num, den):
    if not (_nat(size) and size and _nat(num) and _nat(den) and 0 < num <= den):
        raise ValueError("rank")
    return (size*num + den-1)//den

def nearest(values, num, den):
    k = rank(len(values),num,den)
    return sorted(values)[k-1]

def bounded_order(bounds, num, den):
    k = rank(len(bounds),num,den)
    lo = sorted(l for l, _ in bounds)[k-1]
    finite = sorted(h for _, h in bounds if h is not None)
    hi = finite[k-1] if len(finite) >= k else None
    return [lo, hi]

def summarize(plan, rows, num, den, threshold, support_max=None):
    rank(len(plan),num,den)
    if not (_nat(threshold) and (support_max is None or _nat(support_max))):
        raise ValueError("threshold or support")
    slots = {}
    for name in plan:
        if not _name(name) or name in slots:
            raise ValueError("plan identity")
        slots[name] = []
    unplanned = 0
    for name, start_clock, end_clock, start, end in rows:
        if not (_name(name) and _name(start_clock) and _name(end_clock) and _span(start) and _span(end)):
            raise ValueError("row")
        if name in slots:
            slots[name].append((start_clock,end_clock,start,end))
        else:
            unplanned += 1
    details, bounds, exact = {}, [], []
    statuses = {key:0 for key in ("pass","exceed","unknown")}
    for name, rs in sorted(slots.items()):
        lo, hi = 0, support_max
        if len(rs) != 1:
            why = "missing" if not rs else "duplicate"
        else:
            a,b,start,end = rs[0]
            if a != b:
                why = "clock_mismatch"
            elif end[1] < start[0]:
                why = "conflicting_order"
            elif end[0] < start[1]:
                why = "unresolved_order"
            else:
                lo,hi = end[0]-start[1],end[1]-start[0]
                if support_max is not None and hi > support_max:
                    raise ValueError("support inconsistent with accepted interval")
                why = "exact" if lo == hi else "bounded"
                if why == "exact":
                    exact.append(lo)
        label = "exceed" if lo > threshold else "pass" if hi is not None and hi <= threshold else "unknown"
        statuses[label] += 1
        details[name] = {"kind":why,"bounds":[lo,hi],"threshold":label}
        bounds.append((lo,hi))
    return {"planned":len(plan),"unplanned_rows":unplanned,"exact_count":len(exact),
            "exact_only_quantile":nearest(exact,num,den) if exact else None,
            "planned_quantile_bounds":bounded_order(bounds,num,den),
            "threshold_counts":statuses,
            "planned_exceed_count_bounds":[statuses["exceed"],statuses["exceed"]+statuses["unknown"]],
            "details":details}

def report():
    spec = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    n,d,t = spec["num"],spec["den"],spec["threshold"]
    plan=[f"j{i:02d}" for i in range(20)]
    good=[(x,"common","common",(10,10),(11,11)) for x in plan[:18]]
    tail=[(x,"common","common",(10,10),(19,19)) for x in plan[18:]]
    r={}
    for name, present, cap in spec["tail_scenarios"]:
        r[name]=summarize(plan,good+tail[:present],n,d,t,cap)
    for name, case in spec["cards"].items():
        r[name]=summarize(case["plan"],case["rows"],n,d,t)
    return r

if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,ensure_ascii=False))
