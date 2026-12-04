import argparse
from fractions import Fraction as F
from itertools import combinations, product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def reciprocal(p):
    if not 0 < p <= 1:
        raise ValueError("effective probability not eligible")
    return 1 / p


def weighted(rows):
    total = sum(reciprocal(p) for late, p in rows)
    numerator = sum(reciprocal(p) for late, p in rows if late)
    return total, numerator, numerator / total


def raw(rows):
    return F(sum(late for late, p in rows), len(rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", required=True)
    parser.parse_args()
    truth = [False] * 8 + [True] * 2
    # Fixed classroom realizations, not a random number generator.
    before = [(truth[i], F(1, 2)) for i in (0, 1, 2, 3, 8)]
    after = [(truth[i], F(1) if truth[i] else F(1,4)) for i in (0, 1, 8, 9)]
    check(sum(truth) == 2 and len(truth) == 10, "wrong complete fixture")
    check((raw(before), raw(after)) == (F(1,5), F(1,2)), "raw mismatch")
    check(weighted(before) == weighted(after) == (10, 2, F(1,5)), "weighted mismatch")
    source_decision = 8
    observed = 16
    check(source_decision < 10 <= observed, "late fixture invalid")
    wrong_before = [*before[:-1], (True, F(1))]
    check(weighted(wrong_before) == (9, 1, F(1,9)), "wrong-policy check mismatch")
    try:
        reciprocal(F(0))
    except ValueError:
        pass
    else:
        raise RuntimeError("zero probability silently weighted")
    worlds = [weighted([(True,F(1))]), weighted([(True,F(1)),(False,F(1,2))])]
    check(sum(w[0] for w in worlds)/2 == 2 and sum(w[2] for w in worlds)/2 == F(2,3),
          "ratio bias mismatch")
    flags = list(map(set, combinations(range(4),2)))
    values = set()
    grid = 0
    for a, b in product(flags, repeat=2):
        direct = F(len(a & b), 4)
        allowed = [i for i in range(4) if i in a]
        conditional = F(sum(i in b for i in allowed), len(allowed))
        check(direct == F(len(allowed),4) * conditional, "conditional mismatch")
        values.add(direct)
        grid += 1
    check(values == {F(0), F(1,4), F(1,2)} and grid == 36, "grid coverage mismatch")
    print(f"contract=LO086-v1 plans=10/10 observed=5/4 observed_late=1/2 raw=1/5,1/2 "
          f"corrected=1/5,1/5 wrong_epoch=1/9 ratio_bias=2/3 grid={grid} zero_rejects=1")


if __name__ == "__main__":
    main()

