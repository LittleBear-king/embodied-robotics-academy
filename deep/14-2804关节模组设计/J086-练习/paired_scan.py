"""J086 synthetic paired seating/repeats; cannot characterize real hardware."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D
import csv
import io


def values(text):
    trials=defaultdict(lambda:defaultdict(list))
    for row in csv.DictReader(io.StringIO(text)):
        nums=[D(row[k]) for k in ("zero_rad","torque_nm","angle_rad","target_nm","measured_nm")]
        if not all(x.is_finite() for x in nums):
            raise ValueError("nonfinite paper quantity")
        trials[row["case"]][row["branch"]].append(nums)
    if len(trials)!=3:
        raise ValueError("this paper fixture requires three trials")
    return trials


def branch(rows, positive, angle_error=D(".0005")):
    if len(rows)!=2 or len({(r[0],r[3],r[4]) for r in rows})!=1:
        raise ValueError("missing points or mixed reference")
    first, second=sorted(rows,key=lambda r:r[1])
    zero,t1,q1,target,measured=first
    _,t2,q2,_,_=second
    if not (D(".2")<=t1<t2<=D(".6") if positive else D("-.6")<=t1<t2<=D("-.2")):
        raise ValueError("wrong seated branch or span")
    if target != (D(".4") if positive else D("-.4")):
        raise ValueError("wrong independent repeat target")
    d=t2-t1
    s=(q2-q1)/d
    low,high=s-2*angle_error/d,s+2*angle_error/d
    if low<=0:
        raise ValueError("slope not resolved above angular bound")
    return {"compliance":s,"stiffness":1/s,"stiffness_interval":(1/high,1/low),
            "zero_load_extrapolated":q1-zero-s*t1,"repeat_error":measured-target}


def analyze(text):
    reports={}
    series=defaultdict(list)
    for label, sides in sorted(values(text).items()):
        if set(sides)!={"pos","neg"} or len({row[0] for rows in sides.values() for row in rows})!=1:
            raise ValueError("paired directions or common zero evidence missing")
        p,n=branch(sides["pos"],True),branch(sides["neg"],False)
        reports[label]={"pos":p,"neg":n,"paper_branch_separation_rad":
                        p["zero_load_extrapolated"]-n["zero_load_extrapolated"]}
        series["pos"].append(p["repeat_error"])
        series["neg"].append(n["repeat_error"])
    repeat={k:{"observed_span_nm":max(v)-min(v),"mean_error_nm":sum(v)/len(v)}
            for k,v in series.items()}
    return {"trials":reports,"repeatability_summaries":repeat,"hardware_characterized":False}


if __name__=="__main__":
    for k,v in analyze(Path(__file__).with_name("scan.csv").read_text()).items():
        print(k,v)
