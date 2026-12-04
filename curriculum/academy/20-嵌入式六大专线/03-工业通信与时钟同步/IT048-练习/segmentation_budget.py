from fractions import Fraction as F
from itertools import accumulate

HEADER = 12
MIN_SHAPED = 32
GAP = 4
RATE = F(1)


def split(total, ceiling):
    if type(total) is not int or type(ceiling) is not int or min(total, ceiling) <= 0:
        raise ValueError("positive integer sizes required")
    n, tail = divmod(total, ceiling)
    return (ceiling,) * n + ((tail,) if tail else ())


def cost(payload):
    if type(payload) is not int or payload <= 0:
        raise ValueError("positive integer payload required")
    return max(payload + HEADER, MIN_SHAPED) + GAP


def lot(parts, rate=RATE):
    if not parts or rate <= 0:
        raise ValueError("empty lot or invalid rate")
    wire = sum(cost(p) for p in parts)
    return wire, F(wire) / rate, F(sum(parts), wire)


def observe(parts, ready, urgent=8, rate=RATE):
    if ready < 0 or rate <= 0:
        raise ValueError("invalid clock or rate")
    # Each low-priority card is nonpreemptive until its resource-release boundary.
    t = F(0)
    started_low = 0
    for p in parts:
        if t >= ready:
            break
        t += F(cost(p)) / rate
        started_low += 1
    start = max(t, ready)
    own = F(cost(urgent)) / rate
    return start, start - ready + own, started_low


def interruption(whole, ready, boundary, urgent, switch, resume):
    # One already-started abstract card, one allowed internal stopping point.
    if not (0 < ready <= boundary < whole and urgent > 0 and min(switch, resume) >= 0):
        raise ValueError("incompatible synthetic boundary")
    start = boundary + switch
    return start, start + urgent - ready, whole + switch + urgent + resume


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
            raise AssertionError("missing expected rejection")

    one = split(240, 240)
    three = split(240, 80)
    five = split(240, 48)
    eq(one, (240,))
    eq(three, (80, 80, 80))
    eq(five, (48,)*5)
    eq(lot(one), (256, 256, F(15, 16)))
    eq(lot(three), (288, 288, F(5, 6)))
    eq(lot(five), (320, 320, F(3, 4)))
    eq(lot(split(250, 80)), (324, 324, F(125, 162)))
    eq(lot(split(250, 48))[0], 356)
    eq(lot((48, 48, 48, 48, 38, 20))[0], 346)
    eq(cost(8), 36)
    eq(observe(one, 1), (256, 291, 1))
    eq(observe(three, 1), (96, 131, 1))
    eq(observe(five, 1), (64, 99, 1))
    eq(observe(five, 0), (0, 36, 0))
    eq(observe(five, 64), (64, 36, 1))
    eq(observe(five, 65), (128, 99, 2))
    eq(observe(five, F(1, 2)), (64, F(199, 2), 1))
    eq(observe(five, 330), (330, 36, 5))
    eq(observe(five, F(1, 2), rate=F(2)), (32, F(99, 2), 1))
    eq(max(cost(p) for p in five) + cost(8), 100)
    eq(interruption(256, 1, 64, 36, 4, 8), (68, 103, 304))
    eq(interruption(256, F(1, 2), 64, 36, 4, 8)[1], F(207, 2))
    invalid(lambda: interruption(256, 65, 64, 36, 4, 8))
    invalid(lambda: lot(()))
    invalid(lambda: split(240, 0))
    invalid(lambda: cost(0))
    invalid(lambda: observe(five, -1))

    phases = 0
    for parts in (one, three, five, split(250, 48), (48, 48, 48, 48, 38, 20)):
        boundaries = (0, *accumulate(cost(p) for p in parts))
        largest = max(cost(p) for p in parts)
        seen = []
        for t2 in range(2 * boundaries[-1] + 1):
            t = F(t2, 2)
            start, response, _ = observe(parts, t)
            assert start == min(b for b in boundaries if b >= t)
            assert 36 <= response <= largest + 36
            seen.append(response)
            phases += 1
        assert max(seen) == largest + 36 - F(1, 2)
    print(f"PASS: {fixed} fixed checks, {phases} half-slot phase comparisons")


if __name__ == "__main__":
    main()
