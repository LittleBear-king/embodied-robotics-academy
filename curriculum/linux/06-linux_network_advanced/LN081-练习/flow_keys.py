from collections import Counter, deque
from fractions import Fraction
from itertools import product

FLOWS = ("A1", "A2", "B1")
TENANT = {"A1": "A", "A2": "A", "B1": "B"}

def need(ok, what):
    if not ok:
        raise RuntimeError(what)

def schedule(jobs, keys):
    queues = {}
    for i, flow in enumerate(jobs):
        queues.setdefault(keys[flow], deque()).append(i)
    active = deque(queues)
    done = []
    while active:
        key = active.popleft()
        done.append(queues[key].popleft())
        if queues[key]:
            active.append(key)
    return tuple(done)

def oracle(jobs, keys):
    first = {}
    ranked = []
    for i, flow in enumerate(jobs):
        key = keys[flow]
        first.setdefault(key, i)
        ordinal = sum(keys[earlier] == key for earlier in jobs[:i])
        ranked.append((ordinal, first[key], i))
    return tuple(i for _, _, i in sorted(ranked))

def measure(jobs, events, cutoff=6):
    share = Counter(TENANT[jobs[i]] for i in events[:cutoff])
    times = {f: tuple(t for t, i in enumerate(events, 1) if jobs[i] == f) for f in FLOWS}
    x, y = (share[k] for k in "AB")
    score = Fraction((x + y)**2, 2*(x*x + y*y)) if x or y else None
    return (x, y), times, score

def main():
    jobs = tuple(f for f in FLOWS for _ in range(4))
    by_tenant = schedule(jobs, TENANT)
    by_flow = schedule(jobs, dict(zip(FLOWS, FLOWS)))
    coll = schedule(jobs, dict.fromkeys(FLOWS, 0))
    a, b, c = (measure(jobs, e) for e in (by_tenant, by_flow, coll))
    checks = (
        a == ((3, 3), {"A1": (1,3,5,7), "A2": (9,10,11,12), "B1": (2,4,6,8)}, Fraction(1)),
        b == ((4, 2), {"A1": (1,4,7,10), "A2": (2,5,8,11), "B1": (3,6,9,12)}, Fraction(9, 10)),
        c == ((6, 0), {"A1": (1,2,3,4), "A2": (5,6,7,8), "B1": (9,10,11,12)}, Fraction(1, 2)),
        all(set(e) == set(range(12)) and len(e) == 12 for e in (by_tenant, by_flow, coll)),
        b[1]["B1"][-1] == c[1]["B1"][-1] and b[1]["B1"][0] != c[1]["B1"][0],
        measure(jobs, by_tenant, 12)[0] == measure(jobs, by_flow, 12)[0] == (8, 4),
        measure(jobs, by_flow, 0)[2] is None,
        schedule((), TENANT) == (),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for size in range(6):
        for jobseq, bucket in product(product(FLOWS, repeat=size), product(range(3), repeat=3)):
            keys = dict(zip(FLOWS, bucket))
            need(schedule(jobseq, keys) == oracle(jobseq, keys), (jobseq, bucket))
            n += 1
    print("same 12 jobs: tenant/flow/collapsed prefix shares A:B 3:3 / 4:2 / 6:0")
    print("B1 latest 8/12/12 but earliest 2/3/9; fixed unit work; no network")
    print(f"8 fixed checks; {n} independent rank comparisons; synthetic only")

if __name__ == "__main__":
    main()
