"""J087 synthetic exposure/censor accounting. Never executes physical tests."""
import json
from collections import defaultdict
from pathlib import Path

SCOPE={
    "cycle": {"horizon":100,"unit":"paper_cycles"},
    "impact": {"horizon":5,"unit":"paper_event_count"},
    "vibration": {"horizon":10,"unit":"paper_minutes"}
}


def audit(rows):
    groups=defaultdict(list)
    ids=set()
    for r in rows:
        if set(r)!={"id","mode","exposure","event"} or not isinstance(r["id"],str) or not r["id"] or r["id"] in ids:
            raise ValueError("bad row or duplicate sample")
        ids.add(r["id"])
        mode,x,status=r["mode"],r["exposure"],r["event"]
        if mode not in SCOPE or type(x) is not int or status not in {"completed","censored","failure"}:
            raise ValueError("unknown mode or malformed exposure")
        h=SCOPE[mode]["horizon"]
        if not 0 < x <= h or (status=="completed" and x!=h) or (status=="censored" and x>=h):
            raise ValueError("status inconsistent with horizon")
        groups[mode].append((x,status))
    if not groups:
        raise ValueError("empty scope")
    return {k:ledger(k,v) for k,v in sorted(groups.items())}


def ledger(mode, records):
    h=SCOPE[mode]["horizon"]
    n=len(records)
    by_time=defaultdict(list)
    for time,event in records:
        by_time[time].append(event)
    survival=1.0
    risk=n
    points=[]
    for time,events in sorted(by_time.items()):
        failures=events.count("failure")
        removed=len(events)
        if failures:
            survival*=(risk-failures)/risk
        points.append((time,risk,failures,events.count("censored"),survival))
        risk-=removed
    complete=sum(e=="completed" for _,e in records)
    failure=sum(e=="failure" for _,e in records)
    censor=sum(e=="censored" for _,e in records)
    # Only a didactic bound conditional on independent Bernoulli full-horizon samples.
    bound=1-.05**(1/n) if complete==n else None
    return {"entered":n,"completed":complete,"failed":failure,"censored":censor,
            "unit":SCOPE[mode]["unit"],"horizon":h,"illustrative_steps":points,
            "zero_failure_conditional_upper":bound,"physical_rating":False}


if __name__=="__main__":
    r=json.loads(Path(__file__).with_name("history.json").read_text())
    print(json.dumps(audit(r),sort_keys=True,ensure_ascii=False))
