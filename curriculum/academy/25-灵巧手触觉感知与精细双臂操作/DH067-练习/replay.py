"""Exact, offline endpoint replay; units are arbitrary paper units."""
from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True)
class Cell:
    x: F
    maximum: F

def certificate(left, right, lo, hi, weight, radius=F(0)):
    if left.x >= right.x or min(left.maximum, right.maximum, radius) < 0 or weight <= 0 or lo > hi:
        return ("invalid", ())
    lo, hi = lo-radius, hi+radius
    if lo < left.x or hi > right.x:
        return ("outside", ())
    span = right.x-left.x
    forces = tuple((weight*(right.x-c)/span, weight*(c-left.x)/span) for c in (lo,hi))
    if forces[0][0] > left.maximum:
        return ("left-cap", forces)
    if forces[1][1] > right.maximum:
        return ("right-cap", forces)
    return ("pass", forces)

def require(got, expected):
    if got != expected:
        raise RuntimeError(f"{got!r} != {expected!r}")

def main():
    L,R=Cell(F(0),F(7)),Cell(F(10),F(7))
    require(certificate(L,R,F(3),F(7),F(10)),
            ("pass",((F(7),F(3)),(F(3),F(7)))))
    require(certificate(L,R,F(4),F(8),F(10))[0],"right-cap")
    require(certificate(L,R,F(2),F(6),F(10))[0],"left-cap")
    require(certificate(L,R,F(3),F(7),F(10),F(1))[0],"left-cap")
    require(certificate(L,R,F(0),F(4),F(10),F(1))[0],"outside")
    require(certificate(L,Cell(F(0),F(20)),F(1),F(2),F(10))[0],"invalid")
    require(certificate(L,R,F(7),F(3),F(10))[0],"invalid")
    require(certificate(L,R,F(3),F(7),F(0))[0],"invalid")
    require(certificate(Cell(F(20),F(7)),Cell(F(30),F(7)),F(23),F(27),F(10)),
            certificate(L,R,F(3),F(7),F(10)))
    print("9 explicit checks passed; endpoint witnesses 7/3 and 3/7")

if __name__ == "__main__":
    main()
