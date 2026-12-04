"""SYNTHETIC ONLY: virtual counters and scheduling, no real clock or interface."""
from dataclasses import dataclass,replace
from fractions import Fraction
from itertools import product

@dataclass(frozen=True)
class Stamp:
    item: str
    stage: str
    domain: str
    epoch: int
    counter: int

HZ=3_000_000
DEADLINE=6
# item, arrival, per-item service cost in virtual ticks
PLAN=(("a",0,2),("b",2,2),("c",4,1))


def span(a,b,hz):
    if (a.item,a.domain,a.epoch)!=(b.item,b.domain,b.epoch):
        return "IDENTITY"
    if (a.stage,b.stage)!=("arrive","finish"):
        return "ENDPOINT"
    if type(hz) is not int or hz<=0 or b.counter<a.counter:
        return "RANGE"
    return Fraction((b.counter-a.counter)*1_000_000,hz)


def trace(plan,poll,stamp_cost):
    rows=[]
    free=poll+stamp_cost
    for identity,arrive,work in plan:
        if arrive>poll:
            raise ValueError("outside paper batch")
        start=free
        free=start+work+stamp_cost
        rows.append((identity,arrive,poll,start,free))
    return rows,(sum(x[2] for x in plan),stamp_cost*(len(plan)+1),free-poll,
                 sum(f-a<=DEADLINE for _,a,_,_,f in rows))


def reference(plan,poll,cost):
    elapsed=[None]*cost
    rows=[]
    for label,arrive,work in plan:
        start=len(elapsed)+poll
        elapsed.extend([label]*work)
        elapsed.extend([None]*cost)
        rows.append((label,arrive,poll,start,len(elapsed)+poll))
    return rows


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    base,bs=trace(PLAN,4,0)
    seen,ss=trace(PLAN,4,1)
    a=Stamp("b","arrive","paper-A",1,12)
    b=Stamp("b","finish","paper-A",1,18)
    fixed=[
        (bs,(5,0,5,3)),(ss,(5,4,9,0)),
        ([r[-1]-r[1] for r in base],[6,6,5]),
        ([r[-1]-r[1] for r in seen],[8,9,9]),
        (span(a,b,HZ),Fraction(2)),
        (span(a,replace(b,counter=13),HZ),Fraction(1,3)),
        (span(a,replace(b,domain="paper-B"),HZ),"IDENTITY"),
        (span(a,replace(b,epoch=2),HZ),"IDENTITY"),
        (span(a,replace(b,item="c"),HZ),"IDENTITY"),
        (span(a,replace(b,stage="poll"),HZ),"ENDPOINT"),
        (span(a,replace(b,counter=11),HZ),"RANGE"),
        (span(a,b,0),"RANGE"),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for x,y,z,poll,cost in product(range(1,5),range(1,5),range(1,5),range(4,8),range(4)):
        plan=(("a",0,x),("b",2,y),("c",4,z))
        rows,usage=trace(plan,poll,cost)
        check(rows,reference(plan,poll,cost))
        check(usage[2],usage[0]+usage[1])
        n+=1
    check(n,1024)
    print("SYNTHETIC ONLY: item arrival poll processing-start finish")
    for name,rows,stats in (("bare",base,bs),("instrumented",seen,ss)):
        print(name,*rows,sep="\n")
        print("work / stamps / cycle span / deadline count:",stats)
    print("unit example: 6 and 1 ticks at 3 MHz ->",span(a,b,HZ),
          span(a,replace(b,counter=13),HZ),"virtual us")
    print(f"{len(fixed)} fixed + {n} independent token traces passed")


if __name__=="__main__":
    main()
