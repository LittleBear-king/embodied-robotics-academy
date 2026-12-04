"""SYNTHETIC ONLY: deterministic acceptance bundle, no clocks, sockets or I/O."""
from dataclasses import dataclass, replace
from itertools import product

CAP = {"A": 4, "B": 3, "C": 2}
CUTOFF = {"A": 6, "B": 8, "C": 9}
STAGES = ("accept", "first", "ack", "receive", "read", "decide", "visible")
A_SIDE = {"accept", "first", "ack", "visible"}

@dataclass(frozen=True)
class E:
    seq: int
    tick: int
    task: str
    attempt: int
    stage: str
    lo: int
    hi: int
    generation: int = 1
    direction: str = "A>B"


def fixture():
    rows = [
        (0,"A",1,"accept",0,2), (1,"A",1,"accept",2,4),
        (2,"A",1,"first",0,4), (3,"A",1,"receive",0,4),
        (4,"A",1,"ack",0,4), (4,"B",1,"accept",0,3),
        (5,"A",1,"read",0,4), (5,"B",1,"first",0,3),
        (6,"A",1,"decide",0,4), (6,"B",1,"receive",0,3),
        (7,"A",2,"accept",0,4), (7,"B",1,"ack",0,3),
        (7,"B",1,"read",0,3), (8,"B",1,"decide",0,3),
        (8,"A",2,"first",0,4), (9,"A",2,"receive",0,4),
        (9,"B",1,"visible",0,3), (10,"A",2,"ack",0,4),
        (10,"A",2,"read",0,4), (11,"A",2,"decide",0,4),
        (12,"A",2,"visible",0,4),
    ]
    return tuple(E(i,*r) for i,r in enumerate(rows,1))


def totals(table):
    w,n,a,p,r,d,v = map(sum,zip(*table)) if table else (0,)*7
    return w-n, w-a, p-r, r-d


def replay(rows, expected, through):
    if any((r.generation,r.direction)!=(1,"A>B") for r in rows):
        return "IDENTITY"
    ids = [r.seq for r in rows]
    if len(set(ids)) != len(ids):
        return "DUPLICATE"
    if set(ids) != set(expected):
        return "COVERAGE"
    table, decided, visible, history = {}, {}, {}, []
    last = -1
    for e in sorted(rows,key=lambda r:r.seq):
        if e.tick < last or e.tick < 0:
            return "ORDER"
        last = e.tick
        if e.tick > through:
            break
        if e.task not in CAP or e.attempt not in (1,2) or e.stage not in STAGES:
            return "FIELD"
        key = (e.task,e.attempt)
        q = table.setdefault(key,[0]*7)
        i = STAGES.index(e.stage)
        lim = CAP[e.task]
        if e.lo != q[i] or not e.lo < e.hi <= lim:
            return "RANGE"
        if i >= 5 and (e.lo != 0 or e.hi != lim):
            return "INCOMPLETE"
        q[i] = e.hi
        w,n,a,p,r,d,v = q
        if not (v <= d <= r <= p <= n <= w and a <= p):
            return "BOUNDARY"
        if i == 5:
            decided.setdefault(e.task,e.tick)
        if i == 6:
            visible.setdefault(e.task,e.tick)
        history.append((e.seq,e.tick,totals(table.values())))
    return (history, decided, visible)


def oracle(rows, through):
    # Independent final projection using materialized label sets.
    marks = {k:set() for k in STAGES}
    result = {k:{} for k in ("decide","visible")}
    for e in rows:
        if e.tick > through:
            continue
        marks[e.stage].update((e.task,e.attempt,b) for b in range(e.lo,e.hi))
        if e.stage in result:
            result[e.stage].setdefault(e.task,[]).append(e.tick)
    return tuple(len(marks[i]-marks[j]) for i,j in
                 (("accept","first"),("accept","ack"),("receive","read"),("read","decide"))), tuple(
        {k:min(v) for k,v in result[s].items()} for s in ("decide","visible"))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def main():
    base=fixture()
    expected=tuple(range(1,22))
    fixed = [
        (replay(base[:4]+base[5:],expected,12),"COVERAGE"),
        (replay(base+base[-1:],expected,12),"DUPLICATE"),
        (replay((replace(base[0],generation=2),)+base[1:],expected,12),"IDENTITY"),
        (replay((replace(base[0],direction="B>A"),)+base[1:],expected,12),"IDENTITY"),
        (replay((replace(base[0],lo=1),)+base[1:],expected,12),"RANGE"),
        (replay(base[:2]+(replace(base[2],hi=3),)+base[3:],expected,12),"BOUNDARY"),
        (replay(base[:8]+(replace(base[8],hi=3),)+base[9:],expected,12),"INCOMPLETE"),
        (replay((replace(base[0],tick=2),)+base[1:],expected,12),"ORDER"),
    ]
    h,d,v=replay(base,expected,12)
    fixed.extend([(replay(tuple(reversed(base)),expected,12),(h,d,v)),
                  (h[4][-1],(0,0,4,0)),(h[6][-1],(3,3,0,4)),
                  (h[-1][-1],(0,0,0,0)),(d,{"A":6,"B":8}),(v,{"B":9,"A":12})])
    for got,want in fixed:
        check(got,want)
    n=0
    for cutoff,i,j in product(range(13),range(3),range(3)):
        # Change only terminal observations with a legal 0..2 tick suffix.
        rows=base[:-3]+tuple(replace(e,tick=e.tick+i) for e in base[-3:-1])+(
            replace(base[-1],tick=12+i+j),)
        hh,dd,vv=replay(rows,expected,cutoff)
        check((hh[-1][-1],(dd,vv)),oracle(rows,cutoff))
        n+=1
    check(n,117)
    print("SYNTHETIC ONLY: seq tick task attempt stage [lo,hi)")
    for side in ("A","B"):
        print("side",side)
        for e in base:
            if (e.stage in A_SIDE)==(side=="A"):
                print(e.seq,e.tick,e.task,e.attempt,e.stage,e.lo,e.hi)
    print("queue: seq tick / unsent outstanding unread unapplied")
    for row in h:
        print(*row)
    print("commit",d,"visible",v,"plan",CUTOFF)
    print("on time commit/visible:",sum(t<=CUTOFF[k] for k,t in d.items()),
          sum(t<=CUTOFF[k] for k,t in v.items()))
    print("missing ACK row:",replay(base[:4]+base[5:],expected,12))
    print(f"{len(fixed)} fixed + {n} independent label projections passed")


if __name__=="__main__":
    main()
