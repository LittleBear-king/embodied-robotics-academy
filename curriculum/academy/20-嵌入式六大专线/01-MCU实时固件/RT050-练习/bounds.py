"""Pure integer audit of a paper FIFO, not a real device or readiness test."""
from collections import deque
from itertools import product
import sys


def event(offers, service, depth):
    queue, rejected, completed = deque(), [], []
    for t,(offered,allowed) in enumerate(zip(offers,service)):
        for i in range(offered):
            token = (t,i)
            if len(queue) < depth:
                queue.append(token)
            else:
                rejected.append(token)
        if allowed and queue:
            token = queue.popleft()
            completed.append((token,t+1))
    return completed, rejected, list(queue)


def count_and_rank(offers, service, depth):
    accepted, rejected, completions = [], [], []
    taken = 0
    for t,(offered,allowed) in enumerate(zip(offers,service)):
        room = depth - (len(accepted)-taken)
        fill = min(room,offered)
        accepted.extend((t,i) for i in range(fill))
        rejected.extend((t,i) for i in range(fill,offered))
        if allowed and taken < len(accepted):
            completions.append(t+1)
            taken += 1
    return list(zip(accepted,completions)), rejected, accepted[taken:]


def audit(offers, service, depth, budget):
    if len(offers) != len(service):
        raise ValueError("time domains differ")
    if any(n < 0 for n in offers) or any(s not in (0,1) for s in service):
        raise ValueError("outside model")
    if depth < 1:
        raise ValueError("no reserve")
    completed,rejected,pending = event(offers,service,depth)
    late = [(x,t) for x,t in completed if t-x[0] > 3]
    statuses = (64 + 16*depth <= budget,
                "fail" if late else ("unknown" if pending else
                                     ("pass" if completed else "not-covered")),
                len(rejected) <= 1)
    return statuses, len(rejected), len(late), len(pending)


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def main():
    offers = (3,1,0,0,0,0)
    service = (0,0,1,1,1,1)
    rows = [audit(offers,service,d,112) for d in range(1,5)]
    check(rows,[((True,"pass",False),3,0,0),
                ((True,"fail",False),2,1,0),
                ((True,"fail",True),1,2,0),
                ((False,"fail",True),0,3,0)])
    check(audit((1,), (0,),1,112), ((True,"unknown",True),0,0,1))
    check(audit((0,), (0,),1,112), ((True,"not-covered",True),0,0,0))
    n = 0
    for offers,service,depth in product(product(range(3),repeat=4),
                                        product(range(2),repeat=4),
                                        range(1,5)):
        a,b,c = event(offers,service,depth)
        check((a,b,c),count_and_rank(offers,service,depth))
        check(len(a)+len(b)+len(c),sum(offers))
        n += 1
    print(f"3 fixed groups; {n} independent comparisons")
    if "report" in sys.argv:
        for depth,row in enumerate(rows,1):
            print(depth,row)


if __name__ == "__main__":
    main()
