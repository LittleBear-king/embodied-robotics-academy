from fractions import Fraction as F
from itertools import product


def exchange(t, forward, reverse, dwell, rate=F(1), b=F(0)):
    if rate <= 0 or min(forward, reverse, dwell) < 0:
        raise ValueError("invalid synthetic world")
    receive = t + forward
    respond = receive + dwell
    return F(t), rate * receive + b, rate * respond + b, F(respond + reverse)


def summaries(row):
    t1, t2, t3, t4 = map(F, row)
    if t3 < t2 or t4 < t1:
        raise ValueError("reversed local events")
    forward, reverse = t2 - t1, t4 - t3
    return (forward - reverse) / 2, (forward + reverse) / 2


def fit_common(first, last):
    (a, b), (c, d) = first, last
    if a >= c or b >= d:
        raise ValueError("positive common-event baseline required")
    rate = F(d - b) / (c - a)
    return rate, b - rate * a


def normalized(row, rate):
    if rate <= 0:
        raise ValueError("positive rate required")
    t1, t2, t3, t4 = map(F, row)
    return summaries((t1, t2 / rate, t3 / rate, t4))


def supported_phase(row, rate, delta_min, delta_max):
    provisional, average = normalized(row, rate)
    if delta_min > delta_max:
        raise ValueError("invalid directional difference interval")
    span = 2 * average
    lo, hi = max(delta_min, -span), min(delta_max, span)
    if lo > hi:
        raise ValueError("path constraints contradict observations")
    return provisional - F(hi) / 2, provisional - F(lo) / 2


def exact_paths(row, rate, b):
    if rate <= 0:
        raise ValueError("positive rate required")
    t1, t2, t3, t4 = map(F, row)
    receive, respond = (t2-b)/rate, (t3-b)/rate
    distances = receive-t1, t4-respond, respond-receive
    if min(distances) < 0:
        raise ValueError("inconsistent known clock map")
    return distances


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def invalid(fn):
        nonlocal fixed
        try:
            fn()
        except ValueError:
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    a = exchange(100, 8, 4, 20, b=4)
    b = exchange(100, 6, 6, 20, b=6)
    eq(a, (100,112,132,132))
    eq(a, b)
    eq(summaries(a), (6,6))
    eq(exact_paths(a, 1, 4), (8,4,20))
    eq(exact_paths(a, 1, 6), (6,6,20))
    eq(supported_phase(a, 1, -4, 4), (4,8))
    eq(supported_phase(a, 1, 0, 4), (4,6))
    eq(supported_phase(a, 1, -50, 50), (0,12))
    eq(supported_phase(a, 1, 12, 12), (0,0))
    invalid(lambda: supported_phase(a, 1, 13, 15))

    rate = F(101,100)
    row = exchange(100, 8, 4, 20, rate, 5)
    eq(row, (100,F(2852,25),F(3357,25),132))
    eq(summaries(row), (F(409,50),F(59,10)))
    eq(row, exchange(100, F(59,10), F(59,10), F(101,5), b=F(409,50)))
    eq(normalized(row, rate), (F(702,101),6))
    q, check = supported_phase(row, rate, 4, 4)
    eq((q, check, q*rate), (F(500,101),F(500,101),5))
    eq(exact_paths(row, rate, q*rate), (8,4,20))
    with_dwell = exchange(100, 8, 4, 40, rate, 5)
    eq(summaries(with_dwell)[1], F(29,5))
    eq(normalized(with_dwell, rate), normalized(row, rate))
    eq(fit_common((10,16),(110,117)), (rate,F(59,10)))
    eq(exchange(10, 6, 0, 0)[1], 16)
    eq(exchange(110, 7, 0, 0)[1], 117)
    eq(exchange(10, 0, 0, 0, rate, F(59,10))[1], 16)
    eq(exchange(110, 0, 0, 0, rate, F(59,10))[1], 117)
    invalid(lambda: summaries((1,3,2,4)))
    invalid(lambda: normalized(row, 0))
    invalid(lambda: fit_common((1,2),(1,3)))
    invalid(lambda: exact_paths(a, 1, 20))

    grid = 0
    for s, base, forward, reverse, dwell in product(
            (F(99,100), F(1), F(101,100)), (-3,0,5), range(5), range(5), (0,2,20)):
        pair = exchange(100, forward, reverse, dwell, s, base)
        raw_o, raw_d = summaries(pair)
        instant = base + (s-1) * (100 + forward + F(dwell,2))
        delta = forward-reverse
        assert raw_o == instant + F(delta,2)
        assert raw_d == F(forward + reverse,2) - (s-1) * F(dwell,2)
        o, d = normalized(pair, s)
        assert o == F(base)/s + F(delta,2)
        assert d == F(forward + reverse,2)
        pin = supported_phase(pair, s, delta, delta)
        assert pin == (F(base)/s, F(base)/s)
        assert exact_paths(pair, s, base) == (forward, reverse, dwell)
        grid += 1
    print("SYNTHETIC ONLY; no real clock or interface accessed")
    print(f"PASS: {fixed} fixed checks and {grid} exact two-clock contrasts")


if __name__ == "__main__":
    main()
