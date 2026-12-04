"""SYNTHETIC ONLY: pure manifest and resource accounting."""
from dataclasses import dataclass,replace
from itertools import product

@dataclass(frozen=True)
class Manifest:
    scope: str = "paper"
    clock: str = "tick-v1"
    source: str = "static"
    identities: tuple = ("a","b","c","d","e","f")
    budget: tuple = (12,8,6) # compute ticks, memory tokens, sink record slots
    unrelated: tuple = (0,0,0)
    host_link: bool = False
    shared_writer: bool = False

BASE=Manifest()
DATA=(("a",4,2,1),("b",2,3,1),("c",4,3,0),
      ("d",0,0,0),("e",0,0,1),("f",1,0,0))
OUT=("done","done","pending","not-started","done","unknown")


def audit(manifest, rows, outcomes):
    if (manifest.scope,manifest.clock,manifest.source)!=("paper","tick-v1","static"):
        return "UNSUPPORTED_SCOPE"
    if manifest.host_link or manifest.shared_writer:
        return "ISOLATION_BREACH"
    ids=tuple(r[0] for r in rows)
    if ids!=manifest.identities or len(set(ids))!=len(ids) or len(outcomes)!=len(rows):
        return "COVERAGE"
    if any(type(x) is not int or x<0 for r in rows for x in r[1:]):
        return "RESOURCE_FIELD"
    if any(s not in ("done","pending","not-started","unknown") for s in outcomes):
        return "OUTCOME_FIELD"
    used=tuple(map(sum,zip(*(r[1:] for r in rows))))
    if any(manifest.unrelated):
        return "CONTAMINATED"
    remaining=tuple(a-b for a,b in zip(manifest.budget,used))
    return used,remaining,tuple(outcomes.count(s) for s in ("done","pending","not-started","unknown")),(
        "OVER_BUDGET" if min(remaining)<0 else "ADMISSIBLE")


def independent(rows):
    axes=[set(),set(),set()]
    for item,*weights in rows:
        for axis,w in enumerate(weights):
            axes[axis].update((item,k) for k in range(w))
    return tuple(map(len,axes))


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    fixed=[
        (audit(BASE,DATA,OUT),((11,8,3),(1,0,3),(3,1,1,1),"ADMISSIBLE")),
        (audit(replace(BASE,budget=(10,8,6)),DATA,OUT)[-1],"OVER_BUDGET"),
        (audit(replace(BASE,unrelated=(1,0,0)),DATA,OUT),"CONTAMINATED"),
        (audit(replace(BASE,host_link=True),DATA,OUT),"ISOLATION_BREACH"),
        (audit(replace(BASE,shared_writer=True),DATA,OUT),"ISOLATION_BREACH"),
        (audit(replace(BASE,clock="other"),DATA,OUT),"UNSUPPORTED_SCOPE"),
        (audit(replace(BASE,source="external"),DATA,OUT),"UNSUPPORTED_SCOPE"),
        (audit(BASE,DATA[:-1],OUT[:-1]),"COVERAGE"),
        (audit(BASE,DATA[:1]+DATA[:1]+DATA[2:],OUT),"COVERAGE"),
        (audit(BASE,DATA,OUT[:-1]+("zero",)),"OUTCOME_FIELD"),
        (audit(BASE,DATA[:-1]+(("f",-1,0,0),),OUT),"RESOURCE_FIELD"),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for vals in product(range(4),repeat=6):
        a,b,c,d,e,f=vals
        rows=(("a",a,b,c),("b",d,e,f))
        item=replace(BASE,identities=("a","b"),budget=(4,4,4))
        used,remaining,states,decision=audit(item,rows,("done","unknown"))
        expected=independent(rows)
        check(used,expected)
        check(remaining,tuple(4-x for x in expected))
        check((states,decision),((1,0,0,1),"ADMISSIBLE" if max(expected)<=4 else "OVER_BUDGET"))
        n+=1
    check(n,4096)
    print("SYNTHETIC ONLY:",BASE)
    for r,s in zip(DATA,OUT):
        print(r,s)
    print("used / margins / states / decision:",audit(BASE,DATA,OUT))
    print("same workload but interference:",audit(replace(BASE,unrelated=(1,0,0)),DATA,OUT))
    print(f"{len(fixed)} fixed + {n} independent resource contrasts passed")


if __name__=="__main__":
    main()
