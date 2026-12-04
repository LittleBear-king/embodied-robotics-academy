"""Offline synthetic task stall evidence; no system observations."""
import json
from pathlib import Path

CHANNELS=("progress","state","dependency")
VALUES={"progress":("yes","no"),"state":("ready","blocked","running"),"dependency":("pending","clear")}


def nat(x):
    return type(x) is int and x>=0


def key(x):
    return type(x) is list and len(x)==3 and nat(x[0]) and nat(x[1]) and type(x[2]) is str and bool(x[2])


def same_scope(candidate,want):
    return (type(candidate) is list and all(type(x) is str for x in candidate)
            and len(candidate)==len(set(candidate)) and set(candidate)==set(want))


def rows_from_slots(slots,target,clock):
    return [[i,c,target,clock,v] for i,triple in enumerate(slots)
            for c,v in zip(CHANNELS,triple,strict=True) if v is not None]


def judge(records,target,clock,width,limit):
    grid=[{c:set() for c in CHANNELS} for _ in range(width)]
    for row in records:
        if type(row) is not list or len(row)!=5:
            raise ValueError("event shape")
        i,c,k,d,v=row
        if (not nat(i) or i>=width or c not in CHANNELS or not key(k)
                or type(d) is not str or not d or v not in VALUES[c]):
            raise ValueError("event fields")
        if k==target and d==clock:
            grid[i][c].add(v)
    tags=[]
    for cell in grid:
        p,s,w=(cell[c] for c in CHANNELS)
        if p=={"yes"}:
            tag="progress"
        elif p!={"no"}:
            tag="unknown"
        elif s=={"ready"}:
            tag="ready"
        elif s=={"running"}:
            tag="running"
        elif s=={"blocked"} and w=={"pending"}:
            tag="dependency"
        else:
            tag="unassigned"
        tags.append(tag)
    stopped=width-tags.count("progress")-tags.count("unknown")
    upper=stopped+tags.count("unknown")
    dep=tags.count("dependency")
    dep_upper=dep+tags.count("unassigned")+tags.count("unknown")
    decision="over" if stopped>limit else "within" if upper<=limit else "undecided"
    return tags,(stopped,upper),(dep,dep_upper),decision


def compare(environment,contract,target,scope,limit,baseline,sample):
    if (type(environment) is not list or len(environment)!=3 or any(type(x) is not str or not x for x in environment)
            or type(contract) is not list or len(contract)!=3 or not nat(contract[1]) or contract[1]==0
            or any(type(contract[i]) is not str or not contract[i] for i in (0,2))
            or not key(target) or not same_scope(scope,CHANNELS) or not nat(limit)):
        raise ValueError("course contract")
    results=[]
    for label,card in (("baseline",baseline),("sample",sample)):
        if card["environment"]!=environment or card["contract"]!=contract:
            return label+"-contract",None,None,None
        if not same_scope(card["scope"],scope):
            return label+"-scope",None,None,None
        if card["coverage"] is not True:
            return label+"-coverage",None,None,None
        if "events" in card:
            rows=card["events"]
        else:
            if len(card["slots"])!=contract[1]:
                raise ValueError("slot count")
            rows=rows_from_slots(card["slots"],target,contract[2])
        results.append(judge(rows,target,contract[2],contract[1],limit))
    a,b=results
    delta=(b[1][0]-a[1][1],b[1][1]-a[1][0])
    return "bounds",a,b,delta


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(compare(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
