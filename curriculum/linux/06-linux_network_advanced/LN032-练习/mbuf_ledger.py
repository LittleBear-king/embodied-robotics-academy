"""SYNTHETIC ONLY: immutable descriptor names and integer slot accounting."""
from dataclasses import dataclass,replace
from itertools import product

@dataclass(frozen=True)
class Seg:
    key: str
    owner: str
    cap: int
    off: int
    used: int

CHAIN=(Seg("a","u",16,4,8),Seg("b","v",12,2,5))
CLONE=(Seg("c","u",16,4,8),Seg("d","v",12,2,5))


def examine(rows, n, size):
    if not rows or len(rows)!=n or len({r.key for r in rows})!=n:
        return "CHAIN"
    if any(not(0<=r.off<=r.cap and 0<=r.used<=r.cap-r.off) for r in rows):
        return "SPAN"
    if sum(r.used for r in rows)!=size:
        return "TOTAL"
    return tuple((r.off,r.used,r.cap-r.off-r.used) for r in rows)


def capacity(groups):
    payloads={}
    refs={}
    keys=set()
    for rows in groups:
        for r in rows:
            if r.key in keys or r.owner in payloads and payloads[r.owner]!=r.cap:
                return "IDENTITY"
            keys.add(r.key)
            payloads[r.owner]=r.cap
            refs[r.owner]=refs.get(r.owner,0)+1
    return len(keys),sum(payloads.values()),refs


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    fixed=[
        (examine(CHAIN,2,13),((4,8,4),(2,5,5))),
        (examine(CHAIN,2,8),"TOTAL"),
        (examine(CHAIN,1,13),"CHAIN"),
        (examine(CHAIN[:1]+(replace(CHAIN[1],used=11),),2,19),"SPAN"),
        (examine((CHAIN[0],CHAIN[0]),2,16),"CHAIN"),
        (examine((Seg("k","o",4,4,0),),1,0),((4,0,0),)),
        (capacity((CHAIN,)),(2,28,{"u":1,"v":1})),
        (capacity((CHAIN,CLONE)),(4,28,{"u":2,"v":2})),
        (capacity((CLONE,)),(2,28,{"u":1,"v":1})),
        (capacity(()),(0,0,{})),
        (capacity((CHAIN,CHAIN)),"IDENTITY"),
        (capacity((CHAIN,(replace(CLONE[0],cap=20),))),"IDENTITY"),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for cap,off,used in product(range(7),repeat=3):
        loc=set(range(cap))
        head=set(range(off))
        active=set(range(off,off+used))
        if not (head|active)<=loc:
            expected="SPAN"
        else:
            expected=((len(head),len(active),len(loc-head-active)),)
        check(examine((Seg("x","y",cap,off,used),),1,used),expected)
        n+=1
    check(n,343)
    print("SYNTHETIC ONLY: head promises segments=2 total=13")
    print("per segment head/data/tail:",examine(CHAIN,2,13))
    for label,groups in (("base",(CHAIN,)),("both",(CHAIN,CLONE)),("clone-only",(CLONE,)),("empty",())):
        print(label,"descriptors / unique provisioned capacity / refs:",capacity(groups))
    print(f"{len(fixed)} fixed + {n} independent slot contrasts passed")


if __name__=="__main__":
    main()
