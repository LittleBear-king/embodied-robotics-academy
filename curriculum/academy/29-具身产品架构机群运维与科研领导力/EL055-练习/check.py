from collections import defaultdict
from fractions import Fraction
from itertools import product


def mean(values):
    if not values:
        raise ValueError("no observation")
    return Fraction(sum(values), len(values))


def aggregate(rows):
    identities = set()
    by_card = defaultdict(list)
    for card, visit, reading in rows:
        if (card, visit) in identities:
            raise ValueError("duplicate visit identity")
        identities.add((card, visit))
        by_card[card].append(reading)
    return mean([r[2] for r in rows]), mean([mean(xs) for xs in by_card.values()])


def expect(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual} != {expected}")
    print(f"{label}: {actual}")


def variance(values):
    center = mean(values)
    return mean([(x - center) ** 2 for x in values])


def paired(outcomes):
    records = {}
    for card, situation, value in outcomes:
        if situation not in ("left", "right") or (card, situation) in records:
            raise ValueError("bad pairing key")
        records[card, situation] = value
    complete = [card for card, situation in records if situation == "left"
                and (card, "right") in records]
    return len(complete), mean([records[c, "right"] - records[c, "left"] for c in complete])


def run():
    rows = [("A", i, 9) for i in range(3)] + [("B", 0, 1)]
    expect("row and card means", aggregate(rows), (7, 5))
    more = rows + [("A", i, 9) for i in range(3, 7)]
    expect("unbalanced rereading", aggregate(more), (8, 5))
    expect("balanced repeated mean", aggregate([("A", i, 9) for i in range(3)] +
                                               [("B", i, 1) for i in range(3)]), (5, 5))
    try:
        aggregate(rows + [rows[0]])
    except ValueError as exc:
        expect("duplicate read rejected", str(exc), "duplicate visit identity")
    else:
        raise AssertionError("accepted duplicate read")

    shared_means = [mean([a, a, a, b, b, b]) for a,b in product((-1,1), repeat=2)]
    independent_means = [mean(list(xs)) for xs in product((-1,1), repeat=6)]
    expect("world sizes", (len(shared_means), len(independent_means)), (4, 64))
    expect("variance shared versus independent",
           (variance(shared_means), variance(independent_means)), (Fraction(1, 2), Fraction(1, 6)))
    expect("paired estimate and count",
           paired([("A", "left", 1), ("A", "right", 3), ("B", "left", 6),
                   ("B", "right", 7), ("C", "left", 4)]), (2, Fraction(3, 2)))
    expect("paired balanced readings",
           paired([("A", "right", 6), ("B", "left", 6), ("A", "left", 5),
                   ("B", "right", 6)]), (2, Fraction(1, 2)))


if __name__ == "__main__":
    run()
