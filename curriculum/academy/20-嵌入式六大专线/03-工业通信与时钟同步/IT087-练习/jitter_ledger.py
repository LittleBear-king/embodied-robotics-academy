from collections import Counter
from fractions import Fraction
from itertools import product

def verdict(relative, closed, budget):
    if relative is None:
        return "MISS_NO_EVENT" if closed else "UNKNOWN"
    lo, hi = relative
    if lo > hi or lo < 0:
        return "INVALID"
    if hi <= budget:
        return "PASS"
    return "MISS_LATE" if lo > budget else "UNKNOWN"

def summarize(rows, budget=5):
    counts = Counter(verdict(row, covered, budget) for row, covered in rows)
    times = [(i, r[0]) for i, (r, _) in enumerate(rows)
             if r is not None and 0 <= r[0] == r[1]]
    values = sorted(v for _, v in times)
    adjacent = [y-x for (a, x), (b, y) in zip(times, times[1:]) if b == a+1]
    return counts, (
        len(values), min(values), max(values),
        Fraction(sum(values), len(values)), values[(9*len(values)+9)//10-1],
        tuple(adjacent), tuple(i for i, v in times if v == max(values)),
    ) if values else None

def eq(got, want):
    if got != want:
        raise AssertionError((got, want))

def main():
    a = [((2, 2), True)] * 10
    b = a[:]
    b[1] = ((5, 5), True)
    b[2] = ((7, 7), True)
    b[3] = (None, True)
    b[4] = (None, False)
    b[5] = ((4, 6), True)
    b[9] = ((5, 7), True)
    c = [((3, 3), True)]*10
    d = c[:]
    d[-1] = ((18, 18), True)
    counts, aa = summarize(a)
    eq(counts, {"PASS":10})
    eq(aa, (10,2,2,Fraction(2),2,(0,)*9,tuple(range(10))))
    counts, bb = summarize(b)
    eq(counts, {"PASS":5, "MISS_LATE":1, "MISS_NO_EVENT":1, "UNKNOWN":3})
    eq(bb, (6,2,7,Fraction(10,3),7,(3,2,0,0),(2,)))
    eq(summarize(c)[1][4], summarize(d)[1][4])
    eq(summarize(d)[1][2], 18)
    eq(summarize([((5, 5), True)] ) [0], {"PASS":1})
    eq(summarize([((0, 0), True), (None, False), ((0, 0), True)])[1][5], ())
    eq(summarize([]), ({}, None))
    eq(summarize([(None, False)]), ({"UNKNOWN":1}, None))
    n = 0
    for lo, hi, budget, closed in product(range(-2,9), range(-2,9), range(9), (False, True)):
        real = list(range(lo, hi+1))
        if not real or any(x < 0 for x in real):
            expected = "INVALID"
        else:
            outcomes = {x <= budget for x in real}
            expected = {frozenset({True}):"PASS", frozenset({False}):"MISS_LATE",
                        frozenset({True,False}):"UNKNOWN"}[frozenset(outcomes)]
        eq(verdict((lo,hi), closed,budget), expected)
        n += 1
    print(f"SYNTHETIC ONLY PASS: 10 fixed checks; {n} independent deadline contrasts")
    print("B: N=10; on-time=5; late=1; confirmed absent=1; unknown=3; exact n=6; observed max=7")
    print("Same nearest-rank P90=3, maxima 3 and 18; deadline misses 0 and 1")

if __name__ == "__main__":
    main()
