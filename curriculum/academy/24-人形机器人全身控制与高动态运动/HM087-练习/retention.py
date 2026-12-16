"""Finite paper-document bundle audit. No external I/O or physical systems."""
from itertools import product

NAMES = "ABCD"
COST = (2, 2, 2, 1)
EXPECTED = (None, None, "A", "AD", "AB", "ABD", "ABC", "ABCD")


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def legal(bits, budget):
    a, b, c, _ = bits
    return a and (not c or b) and total(bits) <= budget


def total(bits):
    return sum(cost * present for cost, present in zip(COST, bits, strict=True))


def summary(bits):
    if bits is None:
        return None
    return "".join(name for name, present in zip(NAMES, bits, strict=True) if present)


def enumerated(budget, scoring=lambda bits: bits[1:]):
    return max((bits for bits in product((False, True), repeat=4) if legal(bits, budget)),
               key=scoring, default=None)


def derived(budget):
    if budget < 2:
        return None
    # Analytic thresholds of the named lexicographic contract.
    b = budget >= 4
    c = budget >= 6
    d = budget >= 3 + 2 * b + 2 * c
    return True, b, c, d


def main():
    for budget, expected in enumerate(EXPECTED):
        got = enumerated(budget)
        require(got == derived(budget) and summary(got) == expected, "winner")
        print(f"budget={budget} retained={summary(got) or 'none'}")
    require(not legal((True, False, True, False), 4), "dependency")
    require(not legal((False, True, True, True), 7), "mandatory")
    require(not legal((True, True, False, False), 3), "budget")
    weighted = enumerated(4, lambda bits: bits[1] + bits[2] + 10 * bits[3])
    require(summary(weighted) == "AD" and summary(enumerated(4)) == "AB", "different contract")
    require(not set(summary(enumerated(3))) <= set(summary(enumerated(4))), "non-nested")
    print("checks=mandatory,dependency,budget,changed_objective,non_nested_winners")


if __name__ == "__main__":
    main()
