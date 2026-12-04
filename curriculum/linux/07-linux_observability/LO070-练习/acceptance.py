"""Pure integer-grid acceptance, never applies pressure to any system."""
import argparse
from itertools import product

NOMINAL=(2,2,2,2)
BURST=(4,0,4,0)
SUPPLY=(2,2,2,2)
EVIDENCE=(("good",)*8, ("good",)*7+("bad",), ("good",)*7+("unknown",))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def queue(inflow, service):
    counts=[]
    q=0
    for n,s in zip(inflow,service):
        q=max(0,q+n-s)
        counts.append(q)
    return tuple(counts)


def track(inflow, service):
    pending=[]
    backlog=[]
    finished=[]
    for t,(n,s) in enumerate(zip(inflow,service)):
        pending.extend((t,i) for i in range(n))
        finished.extend((arrival,index,t) for arrival,index in pending[:s])
        del pending[:s]
        backlog.append(len(pending))
    return tuple(backlog), tuple(finished)


def integrity(conditions):
    if "bad" in conditions:
        return "fail"
    return "unknown" if "unknown" in conditions else "pass"


def run():
    normal,nf=track(NOMINAL,SUPPLY)
    burst,bf=track(BURST,SUPPLY)
    require(normal==(0,0,0,0) and burst==(2,0,2,0))
    require(len(nf)==len(bf)==8)
    require(sum(t>r for r,_,t in nf)==0 and sum(t>r for r,_,t in bf)==4)
    require(tuple(map(integrity,EVIDENCE))==("pass","fail","unknown"))
    require(max(normal)<=1 and max(burst)>1 and normal[-1]==burst[-1]==0)
    tested=0
    for n in product(range(5),repeat=3):
        for s in product(range(3),repeat=3):
            counted,done=track(n,s)
            require(queue(n,s)==counted)
            require(sum(n)==len(done)+counted[-1])
            require(len({(a,i) for a,i,_ in done})==len(done))
            tested+=1
    require(tested==3375)
    return "LO070 offline: offered=8/8 completed=8/8; peaks=0/2 final=0/0; deadline misses=0/4; result evidence=pass/fail/unknown; grid=3375"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
