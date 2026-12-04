"""Synthetic temperature-allocation planning; no network or material collection."""
from math import isfinite
import json

CLEAN={"zh":900,"en":81,"rare":19,"empty":0}

def plan(counts,tau,draws):
    if not isfinite(tau) or tau<=0 or draws<0 or any(n<0 for n in counts.values()):
        raise ValueError("invalid temperature, draw budget or count")
    weights={k:n**(1/tau) if n else 0.0 for k,n in sorted(counts.items())}
    z=sum(weights.values())
    if not z: raise ValueError("no eligible item")
    lines={}
    for g,w in weights.items():
        n=counts[g]; q=w/z
        lines[g]=dict(count=n,weight=q,expected_draws=draws*q,
            effective_repeat=draws*q/n if n else None,
            expected_unique=n*(1-(1-q/n)**draws) if n else 0)
    return lines

if __name__=="__main__":
    print(json.dumps({tau:plan(CLEAN,tau,1000) for tau in (.5,1,2,100)},indent=2))
