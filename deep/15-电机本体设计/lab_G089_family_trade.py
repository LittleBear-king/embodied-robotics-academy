"""Synthetic normalized turns, fixed geometry premise only. Not a winding or design procedure."""
from fractions import Fraction as F

FAMILY = (F(1), F(3, 2), F(2))
GRID = tuple(F(k, 4) for k in range(41))
CAP_V = F(9)
CAP_HEAT = F(3)


def model(n, w):
    if n is None or w is None:
        return None
    if n <= 0 or w < 0:
        raise ValueError("invalid synthetic coordinates")
    current = 1 / n
    resistance = n**2 + 1
    voltage = n*w + resistance*current
    heat = resistance*current**2 + w**2/9
    return voltage, heat


def state(n, w):
    row = model(n, w)
    if row is None:
        return "UNKNOWN"
    v, h = row
    return ("V" if v > CAP_V else "") + ("H" if h > CAP_HEAT else "") or "IN_PAPER_SET"


def verify():
    for n in FAMILY:
        for w in GRID:
            v, h = model(n, w)
            assert v == n*w + n + 1/n and h == 1 + 1/n**2 + w**2/9
            analytic = w <= 9/n - 1 - 1/n**2 and w**2 <= 9*(2 - 1/n**2)
            assert (state(n, w) == "IN_PAPER_SET") == analytic
    maxima = [max(w for w in GRID if state(n, w) == "IN_PAPER_SET") for n in FAMILY]
    assert maxima == [3, F(7, 2), F(13, 4)]
    assert all(state(n, F(2)) == "IN_PAPER_SET" for n in FAMILY)
    assert state(F(1), F(13, 4)) == "H" and state(F(2), F(7, 2)) == "V"
    assert state(None, F(2)) == "UNKNOWN"
    print("PASS: independent bounds for three shared-geometry paper variants; maxima 3/3.5/3.25")
    print("Dimensionless mathematical comparison only; no real motor or fabrication claims.")


if __name__ == "__main__":
    verify()
