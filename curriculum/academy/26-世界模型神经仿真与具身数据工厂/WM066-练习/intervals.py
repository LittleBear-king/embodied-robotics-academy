from fractions import Fraction as F

CAL = (2, 0, 7, 1, 3, 2, 4, 1)
TEST = ((10, 14), (20, 15), (30, 29), (40, 44))

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def threshold(scores, alpha):
    need(len(scores) > 0, "empty")
    need(0 < alpha < 1, "alpha")
    need(all(s >= 0 for s in scores), "negative")
    exact = (len(scores) + 1) * (1 - alpha)
    k = -(-exact.numerator // exact.denominator)
    if k > len(scores):
        return k, None  # full real line; not radius zero
    return k, sorted(scores)[k - 1]

def interval(center, q):
    return (None, None) if q is None else (center - q, center + q)

def coverage(rows, q):
    need(q is None or q >= 0, "radius")
    need(bool(rows), "no_test")
    flags = []
    for c, y in rows:
        low, high = interval(c, q)
        flags.append(True if q is None else low <= y <= high)
    by_score = tuple(q is None or abs(c - y) <= q for c, y in rows)
    need(tuple(flags) == by_score, "endpoint mismatch")
    return tuple(flags), F(sum(flags), len(flags))

def rejects(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong_rejection")
    else:
        raise ValueError("accepted_bad_input")

def main():
    alpha = F(1, 4)
    k, q = threshold(CAL, alpha)
    need((k, q) == (7, 4), "paper_rank")
    need(threshold(tuple(reversed(CAL)), alpha) == (k, q), "order")
    need(threshold(CAL, F(1, 10)) == (9, None), "unbounded")
    need(coverage(TEST, q) == ((True, False, True, True), F(3, 4)), "paper_coverage")
    need(coverage(TEST, 1)[1] == F(1, 4), "narrow")
    need(coverage(tuple((x, x + 5) for x, _ in TEST), q)[1] == 0, "shift")
    nine = tuple(range(9))
    cnt = sum(new <= threshold(nine[:i] + nine[i + 1:], alpha)[1]
              for i, new in enumerate(nine))
    need(cnt == 7, "rank_rotation")
    tied = (0, 1, 1, 1, 2, 2, 4, 4, 4)
    tied_cnt = sum(new <= threshold(tied[:i] + tied[i + 1:], alpha)[1]
                   for i, new in enumerate(tied))
    need(tied_cnt == 9, "tie_rotation")
    rejects(lambda: threshold((), alpha), "empty")
    rejects(lambda: threshold(CAL, F(0)), "alpha")
    rejects(lambda: threshold((-1, 3), alpha), "negative")
    rejects(lambda: coverage(TEST, -1), "radius")
    rejects(lambda: coverage((), q), "no_test")
    print("n=8 alpha=1/4 k=7 radius=4; alpha=1/10 k=9 unbounded")
    print("fictional test hits=3/4 width=8; radius=1 hits=1/4 width=2; shifted hits=0")
    print("nine-way held index: distinct 7/9, tied 9/9")
    print("five invalid inputs rejected; no real forecasts")

if __name__ == "__main__":
    main()
