"""Finite paper accounting only; no live TTY, USB or device use."""
import argparse
from itertools import product

# accepted, completion state, reported actual length (if any).
A=((4,"ok",4),(3,"ok",3))
B=((4,"ok",4),(3,"error",1))
C=((4,"ok",4),(3,"pending",None))
SLOT=4


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def aggregate(rows, disconnected=False):
    require(all((actual is None)==(state=="pending") for _,state,actual in rows))
    held=[n for n,state,_ in rows if state=="pending"]
    actual=[n for _,_,n in rows if n is not None]
    return (sum(n for n,_,_ in rows),len(held),0 if disconnected else SLOT*len(held),
            sum(actual),sum(state=="error" for _,state,_ in rows))


def run():
    require(aggregate(A)==(7,0,0,7,0))
    require(aggregate(B)==(7,0,0,5,1))
    require(aggregate(C,True)==(7,1,0,4,0))
    require(aggregate(C)==(7,1,4,4,0))
    require(aggregate(((4,"pending",None),(3,"pending",None)))==(7,2,8,0,0))
    count=0
    for sizes in product(range(1,5),repeat=3):
        for states in product(("ok","error","pending"),repeat=3):
            rows=tuple((n,s,n if s=="ok" else (1 if s=="error" else None))
                       for n,s in zip(sizes,states))
            for off in (False,True):
                total,held,reported,actual,errors=aggregate(rows,off)
                busy_ids={i for i,(_,s,_) in enumerate(rows) if s=="pending"}
                expected=sum(1 for i in range(3) for _ in range(SLOT) if i in busy_ids and not off)
                require(reported==expected and held==len(busy_ids))
                require(total==sum(sizes) and actual==sum(a for _,_,a in rows if a is not None))
                require(errors==states.count("error"))
                count+=1
    require(count==3456)
    return "LO073 offline: accepted=7 each; A/B queue=0/0 actual=7/5 errors=0/1; disconnected C report=0 unresolved=1; pre-close proxy=8 vs accepted=7; grid=3456"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
