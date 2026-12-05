from fractions import Fraction as F
from pathlib import Path
import json


def domain(h, limits):
    h=F(h)
    lr,lf,rr,rf=map(F,limits)
    if h<=0 or min(lr,lf,rr,rf)<0:
        raise ValueError("invalid synthetic extent")
    return h,(lr,lf,rr,rf)


def bound(h,k,limits,yaw=None,linear=None):
    h,(lr,lf,rr,rf)=domain(h,limits)
    k=F(k)
    candidates={}
    for side,a,rev,fwd in (("left",1-h*k,lr,lf),("right",1+h*k,rr,rf)):
        if a>0:
            candidates[side+" forward"]=fwd/a
        elif a<0:
            candidates[side+" reverse"]=rev/(-a)
    for label,limit,scale in (("yaw",yaw,abs(k)),("linear",linear,F(1))):
        if limit is not None:
            limit=F(limit)
            if limit<0:
                raise ValueError("negative optional bound")
            if scale!=0:
                candidates[label]=limit/scale
    v=min(candidates.values())
    return v,tuple(sorted(k for k,b in candidates.items() if b==v))


def interval(h,v,limits):
    h,(lr,lf,rr,rf)=domain(h,limits)
    v=F(v)
    if v<=0:
        raise ValueError("curve interval uses positive center speed")
    lo=max(1-lf/v,-1-rr/v)/h
    hi=min(1+lr/v,rf/v-1)/h
    return (lo,hi) if lo<=hi else None


def report(card):
    h,k,v=(F(card[key]) for key in ("h","k","candidate"))
    if v<=0:
        raise ValueError("not a positive candidate")
    cap,active=bound(h,k,card["limits"],card.get("yaw"),card.get("linear"))
    achieved=min(v,cap)
    return dict(name=card["name"],cap=str(cap),positive=cap>0,active=active,
                candidate_feasible=v<=cap,ratio=str(achieved/v),
                curve=str(k) if achieved else None)


if __name__ == "__main__":
    cards=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps([report(x) for x in cards],sort_keys=True))
