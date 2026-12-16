"""Completely invented paper observations; Python standard library."""
from fractions import Fraction as F
from itertools import product

FRAMES = ("clear", "left", "right", "both")
PRIORS = ((4, 2, 1, 1), (1, 1, 2, 4))
EVENTS = {
    "any": frozenset(("left", "right", "both")),
    "left": frozenset(("left", "both")),
    "both": frozenset(("both",)),
    "exactly_one": frozenset(("left", "right")),
}
SENSORS = ("any", "left")


def require(pred, msg):
    if not pred:
        raise RuntimeError(msg)


def canonical(rows, epoch):
    seen = {}
    for frame_epoch, source, obs_id, positive in rows:
        if frame_epoch != epoch:
            raise ValueError("epoch mismatch")
        if source not in SENSORS or type(positive) is not bool:
            raise ValueError("undeclared observation")
        key = source, obs_id
        if key in seen and seen[key] != positive:
            raise ValueError("conflicting copy")
        seen[key] = positive
    return tuple((source, oid, seen[(source, oid)]) for source, oid in sorted(seen))


def belief(raw, rows):
    """Sequential Bayes update as exact rational arrays."""
    b = [F(v, sum(raw)) for v in raw]
    for sensor, _, flag in rows:
        b = [p * (F(3, 4) if ((s in EVENTS[sensor]) == flag) else F(1, 4))
             for s, p in zip(FRAMES, b)]
        z = sum(b)
        require(z > 0, "zero compatibility")
        b = [p / z for p in b]
    return b


def marginal(b, event):
    return sum(p for p, s in zip(b, FRAMES) if s in EVENTS[event])


def count_paper(raw, rows, event):
    """Enumerate equally likely hidden ticket sequences, without Bayes recursion."""
    totals = [0, 0]
    for pos, state in enumerate(FRAMES):
        for tosses in product(range(4), repeat=len(rows)):
            valid = True
            for toss, (sensor, _, reply) in zip(tosses, rows):
                real = pos != 0 if sensor == "any" else pos == 1 or pos == 3
                seen = real if toss < 3 else not real
                if seen != reply:
                    valid = False
                    break
            if valid:
                totals[0] += raw[pos]
                if state in EVENTS[event]:
                    totals[1] += raw[pos]
    require(totals[0] > 0, "zero tickets")
    return F(totals[1], totals[0])


def interval(rows, event):
    values = [marginal(belief(raw, rows), event) for raw in PRIORS]
    return min(values), max(values)


def forecast_reset(b, rho):
    return [(1 - rho) * x + rho * F(1, 4) for x in b]


def main():
    cases = 0
    for length in range(5):
        for specs in product(product(SENSORS, (False, True)), repeat=length):
            rows = tuple((sensor, pos, reply) for pos, (sensor, reply) in enumerate(specs))
            left_post, right_post = [belief(raw, rows) for raw in PRIORS]
            for event in EVENTS:
                extremes = interval(rows, event)
                tickets = [count_paper(raw, rows, event) for raw in PRIORS]
                require(extremes == (min(tickets), max(tickets)), "enumerated endpoints")
                for i in range(1, 8):
                    raw = [(8 - i) * x + i * y for x, y in zip(*PRIORS)]
                    value = marginal(belief(raw, rows), event)
                    require(extremes[0] <= value <= extremes[1], "interior containment")
                for rho in (F(0), F(1, 3), F(1)):
                    spread = abs(marginal(forecast_reset(left_post, rho), event)
                                 - marginal(forecast_reset(right_post, rho), event))
                    require(spread == (1-rho) * (extremes[1] - extremes[0]), "reset contraction")
                cases += 1

    first = (7, "any", 1, True)
    once = canonical((first,), 7)
    copy = canonical((first, first), 7)
    fresh = canonical((first, (7, "any", 2, True)), 7)
    require(interval(once, "any") == interval(copy, "any") == (F(3, 4), F(21, 22)), "duplicate mismatch")
    require(interval(fresh, "any") == (F(9, 10), F(63, 64)), "fresh ticket mismatch")
    require(interval(once, "both") == (F(3, 16), F(6, 11)), "both event")

    for bad in ((first, (7, "any", 1, False)), (first, (8, "any", 2, True))):
        try:
            canonical(bad, 7)
        except ValueError:
            continue
        raise RuntimeError("accepted inconsistent input")

    print("enumeration and bounds cases:", cases)
    print("any once / copied / fresh:", interval(once, "any"), interval(copy, "any"), interval(fresh, "any"))
    print("both from positive any:", interval(once, "both"))
    print("conflict and epoch negatives: passed")


if __name__ == "__main__":
    main()
