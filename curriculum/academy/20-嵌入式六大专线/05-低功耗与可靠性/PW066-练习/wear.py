"""Synthetic paper ledger. Does not inspect, write or simulate physical flash."""
from itertools import product
from fractions import Fraction as Q

def closed(n,b,k,u,m,h,c,mode):
    active=b if mode=="spread" else 1
    visits=(n+k-1)//k
    reuse=max(0,visits-active)
    full,extra=divmod(reuse,active)
    distribution=tuple(full+(i<extra) if i<active else 0 for i in range(b))
    total=n*(u+m)+visits*h+reuse*c
    return distribution, total, Q(total,n*u) if n else None

def independent(n,b,k,u,m,h,c,mode):
    active=b if mode=="spread" else 1
    written=0
    erase=[0]*b
    seen=set()
    idx=0
    slots=0
    for item in range(n):
        if slots==0:
            written+=h
            if idx in seen:
                erase[idx]+=1
                written+=c
            seen.add(idx)
        written+=u+m
        slots+=1
        if slots==k:
            slots=0
            idx=(idx+1)%active
    return tuple(erase),written,Q(written,n*u) if n else None

def need(flag, details):
    if not flag:
        raise RuntimeError(details)

def main():
    args=(3,2,4,1,2,3)
    samples=(
        (0,"spread",((0,0,0),0,None)),
        (2,"spread",((0,0,0),12,Q(3,2))),
        (6,"spread",((0,0,0),36,Q(3,2))),
        (7,"spread",((1,0,0),46,Q(23,14))),
        (7,"hot",((3,0,0),52,Q(13,7))),
        (13,"spread",((2,1,1),91,Q(7,4))),
    )
    for n,mode,wanted in samples:
        need(closed(n,*args,mode)==independent(n,*args,mode)==wanted,(n,mode))
    count=0
    for n,b,k,u,m,h,c,mode in product(range(41),range(1,5),range(1,5),
                                      range(1,4),range(3),range(3),range(3),
                                      ("spread","hot")):
        actual=closed(n,b,k,u,m,h,c,mode)
        need(actual==independent(n,b,k,u,m,h,c,mode),(n,b,k,u,m,h,c,mode))
        count+=1
    first_limits=0
    for b,k,w,mode in product(range(1,6),range(1,5),range(1,6),("spread","hot")):
        active=b if mode=="spread" else 1
        first=w*active*k+1
        last=independent(first-1,b,k,4,1,2,3,mode)
        got=independent(first,b,k,4,1,2,3,mode)
        need(max(last[0])<w and max(got[0])==w,("first-at-limit",b,k,w,mode))
        first_limits+=1
    print(f"anchors={len(samples)} ledger_cases={count} crossing_checks={first_limits} hardware=not-run")
    print("7 requests, spread:",closed(7,*args,"spread"))
    print("7 requests, hot:",closed(7,*args,"hot"))
if __name__ == "__main__":
    main()
