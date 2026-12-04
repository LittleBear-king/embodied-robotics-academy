"""Synthetic numeric and quality fields. No real sensor, data acquisition, or actuation."""
from dataclasses import dataclass
from itertools import product
from math import isfinite, isnan
import sys


@dataclass(frozen=True)
class Sample:
    value: float
    status: str
    fresh: bool


def filter_add(a,b):
    reasons=[]
    for pos,s in enumerate((a,b)):
        if s.status!="ok":
            reasons.append((pos,"declared-invalid" if s.status=="invalid" else "unknown-flag"))
        if not s.fresh:
            reasons.append((pos,"stale"))
        if not isfinite(s.value):
            reasons.append((pos,"NaN" if isnan(s.value) else "infinite"))
    if reasons:
        return None,tuple(sorted(reasons))
    out=a.value+b.value
    return (out,()) if isfinite(out) else (None,((2,"nonfinite-result"),))


def oracle(a,b):
    def candidate(s):
        title=s.value.hex()
        label={"nan":"NaN","inf":"infinite","-inf":"infinite"}.get(title)
        return set(filter(None,(
            {"ok":None,"invalid":"declared-invalid","unknown":"unknown-flag"}[s.status],
            None if s.fresh else "stale",
            label)))
    possible=[candidate(a),candidate(b)]
    if any(possible):
        return None,tuple(sorted((i,r) for i,items in enumerate(possible) for r in items))
    out=a.value+b.value
    return (None,((2,"nonfinite-result"),)) if out.hex() in ("inf","-inf","nan") else (out,())


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    ok=Sample(2.0,"ok",True)
    fixed=(
      (ok,Sample(0.0,"ok",True),(2.0,())),
      (ok,Sample(0.0,"invalid",True),(None,((1,"declared-invalid"),))),
      (Sample(float("nan"),"ok",True),ok,(None,((0,"NaN"),))),
      (ok,Sample(float("inf"),"unknown",False),(None,((1,"infinite"),(1,"stale"),(1,"unknown-flag")))),
      (Sample(1e308,"ok",True),Sample(1e308,"ok",True),(None,((2,"nonfinite-result"),))),
      (Sample(-0.0,"ok",True),Sample(0.0,"ok",True),(0.0,())),
    )
    for a,b,w in fixed:
        check(filter_add(a,b),w)
        check(oracle(a,b),w)
    vals=(0.0,-0.0,1.5,-3.0,1e308,-1e308,float("inf"),float("-inf"),float("nan"))
    samples=[Sample(*row) for row in product(vals,("ok","invalid","unknown"),(False,True))]
    n=0
    for a,b in product(samples,repeat=2):
        check(filter_add(a,b),oracle(a,b))
        n+=1
    nan=float("nan")
    check((nan==nan,nan!=nan,nan<0.0,nan>0.0),(False,True,False,False))
    print(f"{len(fixed)} anchors; {n} independent quality comparisons")
    if "report" in sys.argv:
        for _,_,w in fixed:
            print(w)
        print("NaN comparisons",nan==nan,nan!=nan,nan<0.0,nan>0.0)


if __name__=="__main__":
    main()
