"""Strictly fictional IPC timestamps; no actual IPC or workload."""
import argparse
from itertools import combinations_with_replacement

# Object, length, accepted, receiver credited, verified consumed.
A=(("x",2,0,1,2), ("y",4,1,2,4), ("z",6,2,3,6))
B=(("x",2,0,1,2), ("y",4,1,2,4), ("z",6,2,7,8))
D=("q",3,2,3,None)


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def cell_area(a,b,lo,hi):
    return max(0,min(b,hi)-max(a,lo))


def stages(row):
    _,_,a,b,c=row
    require(a<=b and (c is None or b<=c))
    return b-a,None if c is None else c-b,None if c is None else c-a


def summarize(rows):
    return (len(rows),sum(row[1] for row in rows),
        sum(cell_area(r[2],r[3],0,10) for r in rows),
        sum(r[1]*cell_area(r[2],r[3],0,10) for r in rows),
        sum(r[4]<=6 for r in rows))


def run():
    require(summarize(A)==(3,12,3,12,3))
    require(summarize(B)==(3,12,7,36,2))
    require(tuple(map(stages,A))==((1,1,2),(1,2,3),(1,3,4)))
    require(tuple(map(stages,B))==((1,1,2),(1,2,3),(5,1,6)))
    require(stages(D)==(1,None,None))
    n=0
    windows=tuple(combinations_with_replacement(range(6),2))
    for a,b,c,d in combinations_with_replacement(range(6),4):
        for l,h in windows:
            slow=[sum(x<=i<y for i in range(l,h)) for x,y in ((a,b),(b,c),(c,d))]
            require([cell_area(x,y,l,h) for x,y in ((a,b),(b,c),(c,d))]==slow)
            require(sum(slow)==cell_area(a,d,l,h))
            n+=1
    require(n==2646)
    return "LO077 offline: both 3 messages/12 units in 10 ticks; pre-receipt msg-area=3/7 byte-area=12/36; consumed by6=3/2; D partial-known; grid=2646"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
