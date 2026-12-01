"""J078 matched-cases residual ledger; offline fiction only."""
from pathlib import Path
from math import isfinite
from csv import DictReader
from io import StringIO
from statistics import mean


def sign(x):
    return int(x>0)-int(x<0)


def estimate(zero, forward, reverse, timing_s):
    if len(zero)<2 or len(forward)<2 or len(reverse)<2:
        raise ValueError("need independent repeated anchors")
    if not all(map(isfinite,(*zero,*forward,*reverse,timing_s))) or timing_s<0:
        raise ValueError("nonfinite anchors or reversed timestamp delay")
    bias = mean(zero)
    fric = (mean(forward)-mean(reverse))/2
    if fric<0 or abs((mean(forward)+mean(reverse))/2-bias)>0.02:
        raise ValueError("sign or symmetry not supported")
    return bias,fric,timing_s


def rows(text):
    for r in DictReader(StringIO(text)):
        nums = {k: float(r[k]) if r[k] else None for k in
                     ("observed","ideal","velocity","slope","accel","delta_i")}
        if any(nums[k] is None for k in ("observed","ideal","velocity","slope")):
            raise ValueError("missing mandatory observation")
        if not all(isfinite(x) for x in nums.values() if x is not None):
            raise ValueError("nonfinite row")
        yield r["case"], nums


def audit(row, params):
    bias,friction,delay = params
    obs,sim,v,slope,accel,dI = (row[k] for k in
                               ("observed","ideal","velocity","slope","accel","delta_i"))
    residual = obs-sim
    components = {
       "bias": (bias,.01),
       "friction": (friction*sign(v),.02 if v else 0),
       "delay": (-delay*slope,abs(slope)*.01),
       "inertia": ((dI*accel,.01*abs(accel)) if dI is not None and accel is not None else
                   ((0,0) if accel==0 else None))
    }
    known_center = sum(v[0] for v in components.values() if v is not None)
    known_bound = .01+.015+sum(v[1] for v in components.values() if v is not None)
    remainder = residual-known_center
    if any(v is None for v in components.values()):
        decision = "missing_inertia_evidence"
    else:
        decision = "inside_paper_budget" if abs(remainder) <= known_bound else "outside_paper_budget"
    return residual, components, remainder, known_bound, decision


if __name__ == "__main__":
    d = list(rows(Path(__file__).with_name("holdout.csv").read_text()))
    p = estimate([.07,.09],[.19,.21],[-.05,-.03],.04)
    print("bias, odd term, lag:", p)
    for case, row in d:
        print(case, audit(row,p))
