from fractions import Fraction as F
from itertools import product

CARDS = {"even": (0, 0, 0, 1, 1, 2, 2, 2),
         "spike": (0, 0, 0, 0, 0, 0, 0, -8),
         "front": (2, 2, 2, 1, 1, 0, 0, 0)}


def need(test, label):
    if not test:
        raise ValueError(label)


def bounds(rows, count):
    need(count >= 3 and len(rows) == count, "bad count")
    need(tuple(i for i, _ in rows) == tuple(range(1, count + 1)), "bad index")
    a = [abs(x) for _, x in rows]
    n = len(a)
    rank = (3*n+3)//4
    peak = max(a)
    best = span = 0
    for v in a:
        span = span+1 if v > 1 else 0
        best = max(best, span)
    return (F(sum(a), n), sorted(a)[rank-1], peak,
            tuple(i for i, x in rows if abs(x) == peak),
            F(sum(a[-3:]), 3), sum(x > 1 for x in a), best)


def independent(a):
    n = len(a)
    rank = (3*n+3)//4
    q = min(p for p in set(a) if sum(x <= p for x in a) >= rank)
    longest = max([0]+[j-i for i in range(n) for j in range(i+1, n+1)
                       if all(x > 1 for x in a[i:j])])
    return q, longest


def main():
    expected = {"even": (1, 2, 2, (6, 7, 8), 2, 3, 3),
                "spike": (1, 0, 8, (8,), F(8, 3), 1, 1),
                "front": (1, 2, 2, (1, 2, 3), 0, 3, 3)}
    for name, card in CARDS.items():
        report = bounds(tuple(enumerate(card, 1)), 8)
        need(report == expected[name], "hand row")
        print(name, *report)
    for a in product(range(3), repeat=5):
        b = bounds(tuple(enumerate(a, 1)), 5)
        need((b[1], b[6]) == independent(a), "cross-check")
        r = bounds(tuple(enumerate(reversed(a), 1)), 5)
        need((r[0], r[1], r[2], r[5], r[6]) == (b[0], b[1], b[2], b[5], b[6]), "reverse")
    cases = ((tuple(enumerate((1, 2), 1)), 3, "bad count"),
             (((1, 4), (1, 0), (3, 0)), 3, "bad index"),
             (((1, 4), (3, 0), (2, 0)), 3, "bad index"),
             (((1, 4), (2, 0), (4, 0)), 3, "bad index"))
    for rows, n, label in cases:
        try:
            bounds(rows, n)
        except ValueError as exc:
            need(str(exc) == label, "wrong reason")
        else:
            raise ValueError("expected rejection")
    print("243 traces, 243 reversals, 3 hand rows, 4 controls")


if __name__ == "__main__":
    main()
