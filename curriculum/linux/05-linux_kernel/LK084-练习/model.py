"""Offline paper lock-time decomposition. No kernel access."""
from fractions import Fraction
import json
from pathlib import Path

POINTS=("request","acquire","release")


def nat(n):
    return type(n) is int and n>=0


def valid_key(k):
    return (type(k) is list and len(k)==3 and all(nat(t) for t in k[:2])
            and type(k[2]) is str and bool(k[2]))


def set_of(x):
    if type(x) is not list or not all(type(v) is str and v for v in x) or len(set(x))!=len(x):
        raise ValueError("scope shape")
    return set(x)


def span(a,target,window):
    if a["complete"] is not True or type(a["lost"]) is not int or a["lost"]!=0:
        return "coverage",None
    seen={}
    for row in a["events"]:
        if type(row) is not list or len(row)!=4:
            raise ValueError("event shape")
        point,k,clock,t=row
        if point not in POINTS or not valid_key(k) or type(clock) is not str or not clock or not nat(t) or t>=window[1]:
            raise ValueError("event field")
        if k!=target:
            continue
        if clock!=window[2]:
            return "clock",None
        if point in seen:
            return "ambiguous",None
        seen[point]=t
    if len(seen)!=3:
        return "missing",None
    r,g,u=(seen[p] for p in POINTS)
    if not r<=g<=u:
        return "order",None
    return "complete",(g-r,u-g,u-r)


def evaluate(environment,window,target,scopes,arms):
    if (type(environment) is not list or len(environment)!=3 or not all(type(x) is str and x for x in environment)
            or type(window) is not list or len(window)!=3 or not nat(window[1]) or window[1]==0
            or not all(type(window[i]) is str and window[i] for i in (0,2)) or not valid_key(target)):
        raise ValueError("paper contract")
    scope={k:set_of(scopes[k]) for k in ("A","B")}
    if not scope["A"] or not scope["A"]<scope["B"]:
        raise ValueError("B must add a declared observation")
    expected=(("AB",1,"A"),("AB",2,"B"),("BA",1,"B"),("BA",2,"A"))
    if tuple((a["block"],a["position"],a["mode"]) for a in arms)!=expected:
        return "layout",[],None
    witnesses=[]
    for a in arms:
        if a["environment"]!=environment or a["window"]!=window:
            witnesses.append(("contract",None))
        elif set_of(a["scope"])!=scope[a["mode"]]:
            witnesses.append(("scope",None))
        else:
            witnesses.append(span(a,target,window))
    if any(stat!="complete" for stat,v in witnesses):
        return "unpaired",witnesses,None
    ab0,ab1,ba0,ba1=(v for _,v in witnesses)
    dif_ab=tuple(y-x for x,y in zip(ab0,ab1))
    dif_ba=tuple(x-y for x,y in zip(ba0,ba1))
    effect=tuple(Fraction(x+y,2) for x,y in zip(dif_ab,dif_ba))
    position=tuple(Fraction(x-y,2) for x,y in zip(dif_ab,dif_ba))
    return "conditional",witnesses,(dif_ab,dif_ba,effect,position)


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(evaluate(**data),ensure_ascii=False,default=str))


if __name__=="__main__":
    main()
