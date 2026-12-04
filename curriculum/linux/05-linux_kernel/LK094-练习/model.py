"""Paper interval normalization only; no pressure, measurement, or device requests."""
from fractions import Fraction
import json
from pathlib import Path


def word(v):
    return type(v) is str and bool(v)


def nat(v):
    return type(v) is int and v>=0


def key(x):
    return type(x) is list and len(x)==3 and word(x[0]) and nat(x[1]) and word(x[2])


def pair(x):
    return type(x) is list and len(x)==2 and all(nat(k) for k in x)


def measure(card,clock):
    if not key(card["key"]):
        raise ValueError("window identity")
    if card["coverage"] is not True:
        return "coverage",None
    a,b=card["start"],card["end"]
    if a is None or b is None:
        return "missing",None
    for x in (a,b):
        if not key(x["key"]) or not word(x["clock"]) or not pair(x["time"]) or not pair(x["total"]):
            raise ValueError("paper sample shape")
        if x["time"][0]>x["time"][1]:
            raise ValueError("paper time band")
        if x["key"]!=card["key"] or x["clock"]!=clock:
            return "identity",None
    lo,hi=b["time"][0]-a["time"][1],b["time"][1]-a["time"][0]
    if lo<=0:
        return "duration",None
    some,full=(v-u for u,v in zip(a["total"],b["total"]))
    if not 0<=full<=some<=lo:
        return "counter",None
    return "complete",((lo,hi),(some,full),tuple((Fraction(n,hi),Fraction(n,lo)) for n in (some,full)))


def compare(environment,contract,baseline,candidate):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or type(contract) is not list or len(contract)!=3 or not word(contract[0])
            or not nat(contract[1]) or not contract[1] or not word(contract[2])):
        raise ValueError("paper plan")
    if (baseline["environment"]!=environment or baseline["contract"]!=contract):
        return "baseline-contract",None,None,None
    if (candidate["environment"]!=environment or candidate["contract"]!=contract):
        return "candidate-contract",None,None,None
    if (not key(baseline["key"]) or not key(candidate["key"])):
        raise ValueError("paper window key")
    if baseline["key"][0]!=candidate["key"][0]:
        return "scope",None,None,None
    a,b=(measure(x,contract[2]) for x in (baseline,candidate))
    if a[1] is None or b[1] is None:
        return "unproved",a,b,None
    change=tuple((x[0]-y[1],x[1]-y[0]) for y,x in zip(a[1][2],b[1][2]))
    labels=tuple("increase" if lo>0 else "decrease" if hi<0 else "unresolved" for lo,hi in change)
    return "bounded",a,b,(change,labels)


def main():
    print(json.dumps(compare(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False,default=str))


if __name__=="__main__":
    main()
