"""Exact arithmetic on static classroom ledger stamps."""
from fractions import Fraction as F
from itertools import product

PAPER = ((2, 2), (4, 3), (7, 1))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def books(stamps):
    return sum(w for p, w in stamps), sum(p*w for p, w in stamps)


def by_books(stamps, a, b):
    if a >= b:
        raise ValueError("left and right paper marks must be distinct and ordered")
    total, first = books(stamps)
    r = F(first-a*total, b-a)
    return F(total)-r, r


def by_stamp(stamps, a, b):
    left = sum((w*F(b-p, b-a) for p, w in stamps), F(0))
    right = sum((w*F(p-a, b-a) for p, w in stamps), F(0))
    return left, right


def rebuild(shares, a, b):
    l, r = shares
    return l+r, a*l+b*r


def legal(shares, left_limit, right_limit):
    l, r = shares
    return 0 <= l <= left_limit and 0 <= r <= right_limit


def main():
    observed = by_books(PAPER, 1, 7)
    require(observed == (F(19,6), F(17,6)), "paper shares")
    require(books(PAPER) == (6,23) and rebuild(observed, 1, 7) == (6,23), "paper books")
    require(not legal(observed, 3, 4) and legal(observed, 4, 3), "capacity distinction")
    require(by_books(((8,6),), 1, 7) == (-1,7), "outside signs")
    require(by_books(((0,3),(8,3)), 1, 7) == (3,3), "outside contributions cancel")
    require(by_books(((2,2),(5,-2)), 1, 7) == (1,-1), "zero total")
    require(books(((2,2),(5,-2))) == (0,-6), "nonzero weighted sum")
    require(books(((3,1),(4,5))) == books(PAPER), "raw layout not identifiable")
    require(sum(p*p*w for p,w in PAPER) == 105, "paper second weighted sum")
    require(rebuild(tuple(round(v) for v in observed),1,7) == (6,24), "rounding loss")
    require(min(range(7), key=lambda r: abs((6+6*r)-23)) == 3, "nearest integer")
    require(all(6+6*r != 23 for r in range(7)), "no exact integer")
    candidate_right = [by_books(((2,2),(p,3),(7,1)),1,7)[1] for p in range(3,6)]
    require(candidate_right == [F(7,3),F(17,6),F(10,3)], "uncertain position")
    try:
        by_books(PAPER, 2, 2)
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted merged endpoints")

    choices = tuple(product(range(-1,5), range(-1,3)))
    checks = 0
    for a,b in ((-1,2),(0,3),(1,4)):
        for stamps in product(choices, repeat=2):
            shares = by_books(stamps,a,b)
            require(shares == by_stamp(stamps,a,b), ("two calculations", stamps))
            require(rebuild(shares,a,b) == books(stamps), ("independent rebuild", stamps))
            require(by_books(tuple((p+3,w) for p,w in stamps),a+3,b+3) == shares,
                    "common origin")
            require(by_books(tuple((2*p,w) for p,w in stamps),2*a,2*b) == shares,
                    "common units")
            require(by_books(tuple((-p,w) for p,w in stamps),-b,-a) == shares[::-1],
                    "reflected labels")
            checks += 1
    print("PAPER left=19/6 right=17/6 total=6 weighted_sum=23 nearest_integer_right=3")
    print(f"PASS exact_paper_ledgers={checks} independent_routes=2")


if __name__ == "__main__":
    main()
