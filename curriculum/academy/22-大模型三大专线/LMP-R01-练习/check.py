from itertools import product


def interval(s0, s1, e0, e1):
    if s0 > s1 or e0 > e1 or e1 < s0:
        raise ValueError("infeasible")
    return max(0, e0 - s1), e1 - s0


def bounds(rows, k):
    if not 1 <= k <= len(rows):
        raise ValueError("rank")
    lo, hi = zip(*(interval(*row) for row in rows))
    return sorted(lo)[k - 1], sorted(hi)[k - 1]


def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))


def decision(pair, limit):
    lo, hi = pair
    return "pass" if hi <= limit else "fail" if lo > limit else "undetermined"


rows = [(1, 3, 8, 11), (21, 22, 32, 35), (40, 44, 48, 51),
        (60, 62, 61, 65), (80, 81, 100, 104)]
for k in range(1, 6):
    print(k, *bounds(rows, k))
check(bounds(rows, 4), (10, 14))
choices = [range(a,b+1) for a,b in (interval(*r) for r in rows)]
attain = [set() for _ in rows]
for seq in product(*choices):
    for i, x in enumerate(sorted(seq)):
        attain[i].add(x)
for i, s in enumerate(attain, 1):
    lo, hi = bounds(rows, i)
    check(s, set(range(lo, hi+1)))
check(interval(1, 4, 2, 5), (0, 4))
for fn in (lambda: interval(3, 2, 4, 6),
           lambda: interval(8, 9, 1, 7),
           lambda: bounds(rows, 0), lambda: bounds([], 1)):
    try:
        fn()
    except ValueError:
        continue
    raise RuntimeError("bad row or rank accepted")
for t, expected in [(9, "fail"), (10, "undetermined"), (14, "pass")]:
    d = decision(bounds(rows, 4), t)
    check(d, expected)
    print(t, d)
print("witness-and-negative-checks ok")
