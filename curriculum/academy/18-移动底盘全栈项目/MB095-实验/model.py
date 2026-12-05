from fractions import Fraction as F
from math import comb
from pathlib import Path
import json


def fraction(k,n):
    return F(k,n) if n else None


def tailprob(n,f,p,upper):
    indices=range(f,n+1) if upper else range(f+1)
    return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in indices)


def interval(n,f,alpha,grid):
    alpha=F(alpha)
    if not 0<alpha<1 or grid<1 or not 0<=f<=n:
        raise ValueError("invalid classroom counts or confidence")
    if not n:
        return None
    half=alpha/2
    def left():
        a,b=0,grid
        while a+1<b:
            j=(a+b)//2
            if tailprob(n,f,F(j,grid),True)<=half:
                a=j
            else:
                b=j
        return F(a,grid)
    def right():
        a,b=0,grid
        while a+1<b:
            j=(a+b)//2
            if tailprob(n,f,F(j,grid),False)<=half:
                b=j
            else:
                a=j
        return F(b,grid)
    return F(0) if f==0 else left(),F(1) if f==n else right()


def report(card):
    categories=card["bins"]
    if len(categories)!=len(set(categories)) or "unknown" not in categories or card["focus"] not in categories:
        raise ValueError("invalid paper bins")
    counts=dict(success=0,failure=0,withdrawn=0,pending=0)
    by={name:0 for name in categories}
    seen=set()
    for key,state,reason in card["tasks"]:
        if key in seen or state not in counts:
            raise ValueError("duplicate or invalid paper task")
        seen.add(key)
        counts[state]+=1
        if state=="failure":
            by["unknown" if reason is None else reason]+=1
        elif reason is not None:
            raise ValueError("cause outside failure set")
    n=counts["success"]+counts["failure"]
    f=counts["failure"]
    focus=card["focus"]
    enabled=card["binomial_classroom_assumption"] is True
    def ci(total,k):
        return interval(total,k,card["alpha"],card["grid"]) if enabled else None
    return dict(total=len(seen),task_counts=counts,evaluated=n,failures=f,
                failure_rate=fraction(f,n),failure_interval=ci(n,f),
                by_reason={k:dict(count=v,among_failures=fraction(v,f),
                                  among_evaluated=fraction(v,n)) for k,v in by.items()},
                focus_interval=ci(f,by[focus]),interval_model_enabled=enabled,
                alpha=F(card["alpha"]),grid=card["grid"])


if __name__=="__main__":
    fixture=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(report(fixture),sort_keys=True,default=str))
