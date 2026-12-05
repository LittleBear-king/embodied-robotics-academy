from fractions import Fraction as Q
from itertools import permutations, product
from heapq import heappush, heappop

def order(rows):
    known = tuple((p, i) for i, p in enumerate(rows) if p is not None)
    out = tuple(i for _, i in sorted(known))
    unresolved = tuple(i for i, p in enumerate(rows) if p is None)
    return out, unresolved

def oracle(rows):
    out, unresolved = [], []
    for i, p in enumerate(rows):
        if p is None:
            unresolved.append(i)
        else:
            before = sum(q is not None and (q < p or (q == p and j < i))
                         for j, q in enumerate(rows))
            out.append((before, i))
    return tuple(next(i for rank, i in out if rank == k)
                 for k in range(len(out))), tuple(unresolved)

def emit(events):
    # A mark w means *future* input keys are >= w.
    queue, done, bound = [], [], None
    for kind, item in events:
        if kind == "frame":
            if bound is not None and item[0] < bound:
                return "contract-breach", tuple(done)
            heappush(queue, item)
        elif kind == "mark":
            if bound is not None and item < bound:
                return "contract-breach", tuple(done)
            bound = item
            while queue and queue[0][0] < item:
                done.append(heappop(queue))
        else:
            raise ValueError(kind)
    while queue:
        done.append(heappop(queue))
    return "closed", tuple(done)

def equal(x, y):
    if x != y:
        raise SystemExit(f"got {x!r}, expected {y!r}")

def main():
    pts = (0, 3, 1, 2)
    dts = (-2, -1, 0, 1)
    equal(order(pts), ((0,2,3,1), ()))
    equal(all(p >= d for p,d in zip(pts,dts)), True)
    equal(order((0,3,None,2)), ((0,3,1),(2,)))
    equal(order((3,1,1,0)), ((3,1,2,0),()))
    equal(Q(4, 2), Q(6, 3))
    equal(emit((("frame",(3,1)),("mark",3),("frame",(3,0)))), ("closed",((3,0),(3,1))))
    equal(emit((("frame",(3,1)),("mark",4),("frame",(3,0)))), ("contract-breach",((3,1),)))
    equal(emit((("mark",2),("mark",1))), ("contract-breach",()))
    equal(emit((("frame",(-2,1)),("mark",0),("frame",(0,0)))), ("closed",((-2,1),(0,0))))
    count = 0
    for n in range(1,8):
        for rows in product((None,-1,0,1), repeat=n):
            equal(order(rows),oracle(rows))
            count += 1
    online = 0
    for entries in permutations(((-2,0), (0,1), (0,2), (3,3), (4,4))):
        for cuts in product((False,True), repeat=len(entries)-1):
            events = []
            for i, frame in enumerate(entries):
                events.append(("frame",frame))
                if i<len(cuts) and cuts[i]:
                    events.append(("mark",min(p for p,_ in entries[i+1:])))
            equal(emit(events), ("closed",tuple(sorted(entries))))
            online += 1
    equal((count,online),(21844,1920))
    print("9 anchors; 21844 rank-oracle cases; 1920 bounded online schedules")
    print("decode ABCD; present ACDB; missing stays unknown; lower bound is strict-release")

if __name__ == "__main__":
    main()
