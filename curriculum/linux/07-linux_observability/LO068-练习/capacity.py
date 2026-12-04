"""Independent finite capacity and integrity contracts; invented records only."""
import argparse
from itertools import product

CASES=(
    ("A",(2,2,2,2),("good",)*8),
    ("B",(2,2,2,2),("good",)*7+("bad",)),
    ("C",(1,1,1,1),("good",)*8),
    ("D",(1,1,1,1),("good",)*7+("bad",)),
    ("E",(2,2,2,2),("good",)*7+("unknown",)),
)


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def queue(service):
    q=0
    trace=[]
    for s in service:
        q += 2-s
        require(q>=0)
        trace.append(q)
    return tuple(trace)


def integrity(states):
    if "bad" in states:
        return "fail"
    if "unknown" in states:
        return "unknown"
    return "pass"


def run():
    observed=[]
    for name, service, states in CASES:
        q=queue(service)
        require(len(states)==8)
        cap="pass" if q[-1]==0 and max(q)<=1 else "fail"
        observed.append((name,cap,integrity(states),q[-1]))
    require(observed==[
        ("A","pass","pass",0),("B","pass","fail",0),
        ("C","fail","pass",4),("D","fail","fail",4),
        ("E","pass","unknown",0),
    ])
    qcases=0
    for service in product(range(3),repeat=4):
        pending=[]
        counts=[]
        for step, done in enumerate(service):
            pending += [2*step,2*step+1]
            del pending[:done]
            counts.append(len(pending))
        require(queue(service)==tuple(counts))
        qcases+=1
    rcases=0
    for evidence in product(("good","bad","unknown"), repeat=5):
        unknown=evidence.count("unknown")
        worlds={not ("bad" in evidence or any(choice))
                for choice in product((False,True),repeat=unknown)}
        expected="unknown" if len(worlds)==2 else ("pass" if True in worlds else "fail")
        require(integrity(evidence)==expected)
        rcases+=1
    require((qcases,rcases)==(81,243))
    return "LO068 offline: A/B/C/D/E capacity=P/P/F/F/P reliability=P/F/P/F/U; backlog=0/0/4/4/0; queue-grid=81 reliability-grid=243"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
