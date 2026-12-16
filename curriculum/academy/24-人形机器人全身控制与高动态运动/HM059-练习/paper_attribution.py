"""Two independent calculations on static two-rule paper score tables."""
from fractions import Fraction
from itertools import product

KEYS = ((0, 0), (1, 0), (0, 1), (1, 1))
BASE = (10, 12, 13, 18)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def read_cards(cards):
    table = dict(cards)
    if len(cards) != len(table) or set(table) != set(KEYS):
        raise ValueError("incomplete, repeated, or extra paper version")
    return tuple(table[k] for k in KEYS)


def by_coefficients(table):
    old, a_new, b_new, both = table
    a, b = a_new - old, b_new - old
    interaction = both - a_new - b_new + old
    return (both - old, a, b, interaction,
            Fraction(a) + Fraction(interaction, 2),
            Fraction(b) + Fraction(interaction, 2))


def by_paths(table):
    score = dict(zip(KEYS, table))
    allocations = []
    for path in ((KEYS[0], KEYS[1], KEYS[3]), (KEYS[0], KEYS[2], KEYS[3])):
        axis_difference = {}
        for x, y in zip(path, path[1:]):
            axis = 0 if x[0] != y[0] else 1
            axis_difference[axis] = score[y] - score[x]
        allocations.append(axis_difference)
    x, y = allocations
    require(sum(x.values()) == sum(y.values()), "path closure")
    require(y[0] - x[0] == x[1] - y[1], "parallel edges")
    return (sum(x.values()), x[0], y[1], y[0] - x[0],
            Fraction(x[0] + y[0], 2), Fraction(x[1] + y[1], 2))


def exercise():
    baseline = by_coefficients(BASE)
    require(baseline == (8, 2, 3, 3, Fraction(7, 2), Fraction(9, 2)), "paper truth")
    require(baseline == by_paths(BASE), "paper path")
    require(by_coefficients((10, 10, 18, 18))[:4] == (8, 0, 8, 0),
            "first diagonal witness")
    require(by_coefficients((10, 18, 10, 18))[:4] == (8, 8, 0, 0),
            "second diagonal witness")
    require(by_coefficients(tuple(abs(v - 14) for v in BASE))[:4] ==
            (0, -2, -3, 5), "reference magnitude differs")
    cards = list(zip(KEYS, BASE))
    require(read_cards(cards[::-1]) == BASE, "keys rather than positions")
    for invalid in (cards[:-1], cards[:-1] + [cards[0]]):
        try:
            read_cards(invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted an invalid four-cell ledger")

    checks = 0
    for table in product(range(-1, 3), repeat=4):
        total, a, b, i, phi_a, phi_b = by_coefficients(table)
        require((total, a, b, i, phi_a, phi_b) == by_paths(table), "paths")
        old, a_new, b_new, both = table
        rebuilt = tuple(old + a * x + b * y + i * x * y for x, y in KEYS)
        require(rebuilt == table, "round trip")
        require(by_coefficients((old, b_new, a_new, both)) ==
                (total, b, a, i, phi_b, phi_a), "axis exchange")
        require(by_coefficients(tuple(v + 5 for v in table)) ==
                by_coefficients(table), "change of origin")
        require(by_coefficients((a_new, old, both, b_new))[3] == -i, "axis reversal")
        require(phi_a + phi_b == both - old, "attribution balances")
        checks += 1

    completions = [by_paths((10, a, b, 18))
                   for a, b in product(range(11, 14), range(12, 15))]
    require({row[0] for row in completions} == {8}, "diagonal total")
    for column, expected in ((3, (1, 5)), (4, (Fraction(5, 2), Fraction(9, 2))),
                             (5, (Fraction(7, 2), Fraction(11, 2)))):
        values = [row[column] for row in completions]
        require((min(values), max(values)) == expected, "partial bound")
    require((3, 4, 5) not in {row[1:4] for row in completions}, "joint witness")
    print("PAPER total=8 a=2 b=3 interaction=3 shares=7/2,9/2")
    print(f"PASS complete_tables={checks} side_completions={len(completions)}")


if __name__ == "__main__":
    exercise()
