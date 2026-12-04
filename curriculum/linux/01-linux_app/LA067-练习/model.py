import json
from pathlib import Path

def nat(x):
    return type(x) is int and x>=0

def replay(first,period,reads):
    if not nat(first) or not nat(period) or min(first,period)<1 or not all(map(nat,reads)) or reads!=sorted(reads):
        raise ValueError("ledger")
    observed=0
    out=[]
    for now in reads:
        cumulative=max(0,1+(now-first)//period)
        delta=cumulative-observed
        out.append((now,"count" if delta else "would-block",delta if delta else None))
        observed=cumulative
    return out

def phase(first,period,costs,delays):
    if not nat(first) or not nat(period) or min(first,period)<1 or len(costs)!=len(delays) or not all(map(nat,costs+delays)):
        raise ValueError("phase")
    planned=relative=first
    last=0
    absolute_starts=[]
    relative_starts=[]
    for cost,delay in zip(costs,delays):
        start=max(planned+delay,last)
        absolute_starts.append(start)
        last=start+cost
        other=relative+delay
        relative_starts.append(other)
        planned+=period
        relative=other+cost+period
    return absolute_starts,relative_starts

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    x=fixture()
    print("reads",replay(x["first"],x["period"],x["reads"]))
    print("starts",phase(x["first"],x["period"],x["costs"],x["delays"]))
