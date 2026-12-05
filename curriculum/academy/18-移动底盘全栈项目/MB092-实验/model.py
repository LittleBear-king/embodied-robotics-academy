from fractions import Fraction as F
from pathlib import Path
import json


def span(pair):
    a,b=map(F,pair)
    if a>b:
        raise ValueError("reversed paper interval")
    return a,b


def voltage(v,limit):
    lo,hi=span(v)
    limit=F(limit)
    if hi<limit:
        return "low"
    if lo>=limit:
        return "not low"
    return "unknown"


def order(p,c):
    pl,pu=span(p)
    cl,cu=span(c)
    if pu<cl:
        return "voltage before"
    if cu<pl:
        return "count before"
    return "unordered"


def evaluate(case):
    start,end=span(case["window"])
    scope,axis=case["scope"],case["axis"]
    def eligible(item,role):
        return (item is not None and item.get("scope")==scope and item.get("axis")==axis
                and item.get("role")==role and tuple(item.get("window",()))==tuple(case["window"])
                and item.get("coverage") is True)

    V,C=case.get("voltage"),case.get("counter")
    vstate,cstate,delta="unknown","unknown",None
    if eligible(V,case["node"]):
        vstate=voltage(V["range"],case["limit"])
    if eligible(C,case["metric"]):
        lo,hi=C["endpoints"]
        # each endpoint: epoch, paper timestamp, paper count
        if (lo[0]==hi[0] and F(lo[1])==start and F(hi[1])==end
            and type(lo[2]) is int and type(hi[2]) is int and 0<=lo[2]<=hi[2]):
            delta=hi[2]-lo[2]
            cstate="growing" if delta else "zero"
    relation=None
    if (vstate,cstate)==("low","growing"):
        p,c=V.get("event"),C.get("event")
        if p is not None and c is not None:
            a,b=span(p)
            u,v=span(c)
            if start<=a<=b<=end and start<=u<=v<=end:
                relation=order((a,b),(u,v))
    return dict(voltage=vstate,counter=cstate,delta=delta,order=relation,
                coupling="not assessed")


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({x["id"]:evaluate(x) for x in card},sort_keys=True))
