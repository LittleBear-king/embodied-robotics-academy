"""Static synthetic curves; no timers, controller, image or external input."""
from pathlib import Path
from fractions import Fraction as F
import json,sys

def fixture():
    return {
     "linear":[0,4,7,11,8,"linear"],"smooth":[0,4,7,11,8,"smooth"],
     "extended":[0,6,9,15,8,"smooth"],"squeezed":[0,5,6,11,8,"smooth"],
     "asymmetric":[0,3,6,11,8,"smooth"],"zero_hold":[0,4,4,8,8,"smooth"],
     "zero_ramp":[0,0,3,7,8,"smooth"],"reversed":[0,5,4,9,8,"linear"],
     "too_small":[0,4,7,11,7,"smooth"],"no_dwell_receipt":[0,4,None,11,8,"smooth"],
    }

def fmt(q): return str(F(q))
def profile(kind,s):
    return (s,F(1)) if kind=="linear" else (3*s*s-2*s*s*s,6*s-6*s*s)

def derive(a):
    start,down,up,end,d,kind=a
    if any(t is None for t in a[:4]):
        return dict(status="unknown",reasons=["missing-boundary"],details=None)
    if not start<down<=up<end:
        return dict(status="invalid",reasons=["window"],details=None)
    ds=[down-start,end-up]
    p=[F(d,t)*(F(3,2) if kind=="smooth" else 1) for t in ds]
    samples=[]
    for t,initial,sgn in zip(ds,(0,d),(1,-1)):
        samples.append([[fmt(s),fmt(initial+sgn*d*y),fmt(sgn*F(d,t)*v)]
                        for s in map(F,("0","1/4","1/2","3/4","1"))
                        for y,v in [profile(kind,s)]])
    reasons=[]
    if max(p)>3: reasons.append("speed")
    if up-down<3: reasons.append("hold")
    if d!=8: reasons.append("closure-target")
    details=dict(speed_peak=list(map(fmt,p)),plateau=up-down,
                 close_joins=["0","0"] if kind=="smooth" else [fmt(p[0]),fmt(-p[1])],
                 samples=samples)
    return dict(status="fail" if reasons else "pass",reasons=reasons,details=details)

def main():
    x=fixture()
    t=json.dumps(dict(raw=x,result={k:derive(v) for k,v in x.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
