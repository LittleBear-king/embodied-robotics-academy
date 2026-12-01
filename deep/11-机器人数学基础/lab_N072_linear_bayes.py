from fractions import Fraction as Q
from math import exp, isclose


def posterior(mu, var, z, r, h=1, offset=0):
    mu, var, z, r, h, offset = map(Q, (mu, var, z, r, h, offset))
    if var <= 0 or r <= 0:
        raise ValueError("strictly positive variances required")
    precision = 1 / var + h * h / r
    info = mu / var + h * (z - offset) / r
    return info / precision, 1 / precision


def grid_moments():
    xs = [i / 200 for i in range(0, 5001)]
    ws = [exp(-((x - 10)**2 / 4 + (14 - x)**2) / 2) for x in xs]
    total = sum(ws)
    mean = sum(x * w for x, w in zip(xs, ws)) / total
    var = sum((x - mean)**2 * w for x, w in zip(xs, ws)) / total
    return mean, var


def main():
    nominal = posterior(10, 4, 14, 1)
    g = grid_moments()
    assert nominal == (Q(66, 5), Q(4, 5))
    assert all(isclose(x, float(y), abs_tol=1e-9) for x, y in zip(g, nominal))
    print("PASS independent grid integration and exact nominal posterior")
    strong = posterior(10, Q(1, 100), 14, 1)
    assert strong == (Q(1014, 101), Q(1, 101))
    assert strong[1] < nominal[1] and abs(strong[0] - 14) > abs(nominal[0] - 14)
    print("PASS misspecified tight prior makes reported precision rise while realized error worsens")
    assert posterior(10, 4, 31, 4, 2, 3) == nominal
    assert posterior(10, 4, -25, 4, -2, 3) == nominal
    assert posterior(10, 4, 999, 1, 0) == (Q(10), Q(4))
    print("PASS scaled sensor with offset, reverse direction, and zero sensitivity")
    assert posterior(*nominal, 12, 1) == (Q(38, 3), Q(4, 9))
    assert posterior(*posterior(10, 4, 12, 1), 14, 1) == (Q(38, 3), Q(4, 9))
    duplicate = posterior(*nominal, 14, 1)
    assert duplicate == (Q(122, 9), Q(4, 9)) and duplicate != nominal
    print("PASS independent updates commute; incorrectly duplicated data produces false information")
    assert posterior(10_000, 4_000_000, 14_000, 1_000_000) == (nominal[0] * 1000, nominal[1] * 1_000_000)
    print("PASS mean and variance transform with distinct powers of unit scaling")
    for args in [(10, 0, 14, 1), (10, 4, 14, -1)]:
        try:
            posterior(*args)
        except ValueError:
            continue
        raise AssertionError("invalid variance accepted")
    assert Q(4)**2 / Q(5) == Q(16, 5)
    assert Q(4)**2 / Q(101, 100) == Q(1600, 101)
    print("PASS invalid variance guards and independently derived innovation scores")


if __name__ == "__main__":
    main()

