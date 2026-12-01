from fractions import Fraction as Q


WEEKS = (12, 15, 18, 20)
START = 44
RECEIPTS = {2: 10}


def backlog(demand, initial, arrivals):
    net = initial
    trail = []
    for week, required in enumerate(demand, 1):
        net += arrivals.get(week, 0)
        net -= required
        trail.append(net)
    return tuple(trail)


def projected_order(gross, yield_assumption):
    if not 0 < yield_assumption <= 1:
        raise ValueError("invalid yield")
    exact = Q(gross) / yield_assumption
    return -(-exact.numerator // exact.denominator)


def candidate(status):
    return all(status.get(key) is True for key in ("interface", "load", "supply", "reference"))


def main():
    base = backlog(WEEKS, START, RECEIPTS)
    assert base == (32, 27, 9, -11)
    assert backlog(WEEKS, START, {2: 10, 4: 11})[-1] == 0
    print("PASS base cumulative coverage and exact eleven-unit gap")
    late = backlog((12, 15, 33, 20), START, {2: 10, 4: 26})
    assert late == (32, 27, -6, 0)
    print("PASS full horizon balances while earlier service gap still exists")
    assert projected_order(11, Q(9, 10)) == 13
    assert 12 * Q(9, 10) < 11 <= 13 * Q(9, 10)
    print("PASS deterministic yield scenario round-up, never probability or guarantee")
    assert not candidate({"interface": True, "load": True, "supply": False, "reference": True})
    assert not candidate({"interface": True, "load": True, "supply": True})
    assert candidate(dict.fromkeys(("interface", "load", "supply", "reference"), True))
    print("PASS availability and evidence gaps are separate; candidate is not approval")
    assert backlog(WEEKS, START, {}) == (32, 17, -1, -21)
    print("PASS confirmed versus absent receipt changes first shortage and terminal deficit")


if __name__ == "__main__":
    main()

