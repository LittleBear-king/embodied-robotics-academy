from fractions import Fraction as F
from itertools import product

SOURCE = tuple(F(i,5) for i in range(7))


def need(ok, label):
    if not ok:
        raise ValueError(label)


def convert(q):
    need(type(q) is F and q in SOURCE, "source typed catalogue")
    return 3 - 2*q


def real_interval(lo, hi):
    need(lo <= hi, "ordered target interval")
    return tuple(q for q in SOURCE if lo <= convert(q) <= hi)


def inverse(lo, hi):
    need(lo <= hi, "ordered target interval")
    return tuple(q for q in SOURCE if (3-hi)/2 <= q <= (3-lo)/2)


def board(q, grid):
    y = convert(q)
    need(grid > 0, "positive display grid")
    return (y/grid).denominator == 1


def main():
    base = real_interval(F(1),F(13,5))
    need(base == tuple(F(i,5) for i in range(1,6)), "fixed overlap")
    need(convert(F(1,5)) == F(13,5) and convert(F(1)) == 1, "orientation and endpoints")
    need(not any(board(q,F(2,5)) for q in base), "range overlap but incompatible grid")
    need(all(board(q,F(1,5)) for q in base), "compatible grid")
    need(real_interval(F(3),F(3)) == (F(0),), "singleton endpoint")
    need(not real_interval(F(4),F(5)), "empty intersection")
    n = 0
    for lo,hi in product((F(i,5) for i in range(17)),repeat=2):
        if lo <= hi:
            need(real_interval(lo,hi) == inverse(lo,hi), "forward versus inverse")
            n += 1
    for thunk in (lambda: convert(F(1,10)),lambda: convert(1),lambda: real_interval(2,1)):
        try:
            thunk()
        except ValueError:
            continue
        raise RuntimeError("bad input accepted")
    print("closed interval comparisons:", n)
    print("range-compatible source entries:",*(str(q) for q in base))
    print("grid mismatch, reversed endpoints, and invalid input: OK")


if __name__ == "__main__":
    main()
