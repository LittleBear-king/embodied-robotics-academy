"""J098 invented cross-context gates. No product selection or device approval."""
import json
import math
from pathlib import Path

LIMITS={"torque_abs":2,"speed_abs":4,"positive_work_rate":5,"negative_work_rate":2,"duty":.5}


def assess(row):
    if (row["fixture"],row["axis"],row["environment"])!=("paper_A","output","paper_room"):
        return {"state":"paper_context_mismatch","physical_swap_approved":False}
    segments=row["segments"]
    if not segments or any(s[k] is None for s in segments for k in ("t","tau","speed")):
        return {"state":"paper_missing_exposure","physical_swap_approved":False}
    for s in segments:
        if any(type(s[k]) not in (int,float) or not math.isfinite(s[k]) for k in ("t","tau","speed")) or s["t"]<=0:
            raise ValueError("invalid paper load segment")
    total=sum(s["t"] for s in segments)
    # Activity means paper nonzero effort, including static holding.
    active=sum(s["t"] for s in segments if s["tau"]!=0)
    p=[s["tau"]*s["speed"] for s in segments]
    m={"torque_abs":max(abs(s["tau"]) for s in segments),
       "speed_abs":max(abs(s["speed"]) for s in segments),
       "positive_work_rate":max([0,*p]),"negative_work_rate":max([0,*(-x for x in p)]),
       "duty":active/total}
    bad=sorted(k for k,v in m.items() if v>LIMITS[k])
    return {"state":"paper_constraints_conflict" if bad else "paper_envelope_matches",
            "metrics":m,"violations":bad,"physical_swap_approved":False}


def review(d):
    if d["scope"]!="paper_context_only" or not d["cases"]:
        raise ValueError("unexpected use, empty or non-synthetic packet")
    return {name:assess(row) for name,row in d["cases"].items()}


if __name__=="__main__":
    d=json.loads(Path(__file__).with_name("contexts.json").read_text(encoding="utf-8"))
    print(json.dumps(review(d),ensure_ascii=False,sort_keys=True))
