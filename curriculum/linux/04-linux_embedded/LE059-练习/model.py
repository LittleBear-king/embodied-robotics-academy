"""Fictitious maintenance hours only; not a real benchmark."""
import json
from pathlib import Path
from fractions import Fraction as F
FIXTURE=Path(__file__).with_name("cases.json")

def qualify(gates):
    return "reject" if False in gates else "unknown" if None in gates else "pass"

def interval(cost,n,v):
    if type(n) is not int or type(v) is not int or min(n,v)<0:
        raise ValueError("invalid counts")
    bounds=[(F(x),F(x)) if not isinstance(x,(tuple,list)) else tuple(map(F,x)) for x in cost]
    if len(bounds)!=3 or any(not 0<=lo<=hi for lo,hi in bounds):
        raise ValueError("invalid bounds")
    return tuple(sum(x[i]*w for x,w in zip(bounds,(1,n,v))) for i in (0,1))

def compare(a,b,n,v):
    if a["scope"]!=b["scope"]:
        return dict(decision="incomparable")
    x,y=qualify(a["gates"]),qualify(b["gates"])
    if (x,y)!=("pass","pass"):
        tag={("pass","reject"):"only_a",("reject","pass"):"only_b",
             ("reject","reject"):"no_candidate"}.get((x,y),"unknown_gates")
        return dict(decision=tag)
    u,w=interval(a["cost"],n,v),interval(b["cost"],n,v)
    lo,hi=u[0]-w[1],u[1]-w[0]
    decision="a" if hi<0 else "b" if lo>0 else "tie" if lo==hi==0 else "overlap"
    return dict(decision=decision,a=u,b=w,difference=(lo,hi))

def crossover(a,b,v):
    # Only point costs, with an explicit equal-slope status.
    d0=F(a[0])-F(b[0])+v*(F(a[2])-F(b[2]))
    d1=F(a[1])-F(b[1])
    if d1==0:
        return "all" if d0==0 else "none"
    t=-d0/d1
    return t if t>=0 else "none"

def report():
    d=json.loads(FIXTURE.read_text())
    a,b=d["a"],d["b"]
    return dict(short=compare(a,b,4,0),equal=compare(a,b,6,0),long=compare(a,b,10,0),
       ranges=compare(a|{"cost":d["range_a"]},b|{"cost":d["range_b"]},6,0),
       blocked=compare(a|{"gates":[True,False,True]},b,4,0),
       pending=compare(a|{"gates":[True,None,True]},b,4,0),
       crossover=[crossover(a["cost"],b["cost"],v) for v in (0,1)],measurement="not_tested")

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,default=str))
