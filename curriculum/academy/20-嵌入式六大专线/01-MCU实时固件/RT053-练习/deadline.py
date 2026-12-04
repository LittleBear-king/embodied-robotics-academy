"""Paper time and cleanup evidence only. No I/O, timers, or resources are operated."""
from itertools import product
import sys

REQUIRED = {"stopped", "returned", "notified"}


def evaluate(deadline, horizon, complete, cleanup):
    outcome = "pending"
    decided = None
    tokens = set()
    reusable = None
    for t in range(horizon+1):
        if outcome == "pending":
            if t == complete and t <= deadline:
                outcome, decided = "done",t
            elif t == deadline:
                outcome, decided = "timeout",t
        if outcome == "timeout":
            for at,key,kind in cleanup:
                if t == at and t > decided and key == 1 and kind in REQUIRED:
                    tokens.add(kind)
            if tokens == REQUIRED and reusable is None:
                reusable = t
    return outcome, decided, reusable


def interval(deadline, horizon, complete, cleanup):
    if complete is not None and complete <= min(deadline,horizon):
        return "done",complete,None
    if horizon < deadline:
        return "pending",None,None
    qualifying = {kind: [at for at,key,x in cleanup
                          if x == kind and key == 1 and deadline < at <= horizon]
                  for kind in REQUIRED}
    earliest = max(map(min,qualifying.values())) if all(qualifying.values()) else None
    return "timeout",deadline,earliest


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    strong = [(5,1,"stopped"),(6,1,"returned"),(7,1,"notified")]
    noise = [(4,1,"stopped"),(6,2,"stopped"),(5,1,"returned"),(7,1,"notified")]
    cases = [((4,8,4,strong),("done",4,None)),
             ((4,8,5,strong),("timeout",4,7)),
             ((4,8,None,noise),("timeout",4,None)),
             ((4,3,None,[]),("pending",None,None)),
             ((4,6,5,strong),("timeout",4,None))]
    for arg,want in cases:
        check(evaluate(*arg),want)
        check(interval(*arg),want)
    n=0
    kinds=("stopped","returned","notified")
    for d,h,c,stamp,key in product(range(1,5),range(1,8),(None,*range(7)),
                                   product(range(1,6),repeat=3), (1,2)):
        evidence=list(zip(stamp,(1,key,1),kinds))
        check(evaluate(d,h,c,evidence),interval(d,h,c,evidence))
        n+=1
    print(f"{len(cases)} fixed cases; {n} independent comparisons")
    if "report" in sys.argv:
        for _,x in cases:
            print(*x)


if __name__ == "__main__":
    main()
