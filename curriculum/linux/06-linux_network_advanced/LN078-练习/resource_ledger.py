from fractions import Fraction
from itertools import product

GEN = "paper-one"

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def plan(jobs):
    free_a = free_b = 0
    out = []
    for arrival, work_a, work_b in jobs:
        a = max(arrival, free_a)
        x = a + work_a
        b = max(x, free_b)
        y = b + work_b
        out.append((a, x, b, y))
        free_a, free_b = x, y
    return tuple(out)

def oracle(jobs):
    starts = [[None] * 4 for _ in jobs]
    next_job = [0, 0]
    debt = [0, 0]
    tick = 0
    while next_job[1] != len(jobs):
        for stage in (0, 1):
            j = next_job[stage]
            if j == len(jobs):
                continue
            if debt[stage] == 0:
                ready = jobs[j][0] <= tick if stage == 0 else starts[j][1] is not None and starts[j][1] <= tick
                if not ready:
                    continue
                starts[j][2 * stage] = tick
                debt[stage] = jobs[j][stage + 1]
            debt[stage] -= 1
            if not debt[stage]:
                starts[j][2 * stage + 1] = tick + 1
                next_job[stage] += 1
        tick += 1
    return tuple(map(tuple, starts))

def snapshots(trace, records, horizon):
    done = {i for i, (_, _, _, end) in enumerate(trace) if end <= horizon}
    good, rejected = set(), []
    for n, (gen, i, stamp) in enumerate(records):
        if stamp > horizon:
            continue
        if gen != GEN or i not in done or i in good or stamp < trace[i][-1]:
            rejected.append(n)
        else:
            good.add(i)
    return done, good, tuple(rejected)

def demand_limit(jobs):
    n = len(jobs)
    return min(Fraction(n, sum(j[stage] for j in jobs)) for stage in (1, 2))

def main():
    first = ((0, 4, 2),) * 3
    second = ((0, 2, 4),) * 3
    a, b = map(plan, (first, second))
    tail = [(GEN, i, t[-1] + 1) for i, t in enumerate(a)]
    checks = (
        a == ((0, 4, 4, 6), (4, 8, 8, 10), (8, 12, 12, 14)),
        b == ((0, 2, 2, 6), (2, 4, 6, 10), (4, 6, 10, 14)),
        demand_limit(first) == demand_limit(second) == Fraction(1, 4),
        snapshots(a, tail, 10) == snapshots(b, tail, 10) == ({0, 1}, {0}, ()),
        snapshots(a, [(GEN, i, t[-1]) for i, t in enumerate(a)], 10) == ({0, 1}, {0, 1}, ()),
        snapshots(a, [("old", 0, 6), (GEN, 0, 5)] + tail, 10) == ({0, 1}, {0}, (0, 1)),
        snapshots(a, tail + [tail[0]], 10)[-1] == (3,),
        tuple(t[-1] for t in plan(((0, 3, 2),) * 3)) == (5, 8, 11),
        tuple(t[-1] for t in plan(((0, 4, 1),) * 3)) == (5, 9, 13),
        tuple(t[-1] for t in plan(((0, 1, 4),) * 3)) == (5, 9, 13),
        plan(((2, 1, 1), (6, 1, 1))) == ((2, 3, 3, 4), (6, 7, 7, 8)),
        plan(()) == oracle(()) == (),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for gaps, aa, bb in product(product(range(3), repeat=2),
                                product(range(1, 4), repeat=3),
                                product(range(1, 4), repeat=3)):
        arrivals = 0, gaps[0], sum(gaps)
        jobs = tuple(zip(arrivals, aa, bb))
        need(plan(jobs) == oracle(jobs), jobs)
        n += 1
    print("same ends 6/10/14 and bound 1/4; stage demand flips 12/6 versus 6/12")
    print("at horizon 10: completed 2, witnessed 1; early or stale evidence refused")
    print(f"12 fixed checks; {n} independent tick-calendar comparisons; synthetic only")

if __name__ == "__main__":
    main()
