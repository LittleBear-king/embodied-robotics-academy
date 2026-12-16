"""Fictional catalogue types and finite agreement tables only."""

from itertools import product

EDGES = frozenset(("XY", "YZ", "XZ"))
BITS = (0, 1)
PAIRS = tuple(product(BITS, repeat=2))
ALL = frozenset(PAIRS)
EQUAL = frozenset(((0, 0), (1, 1)))
UNEQUAL = ALL - EQUAL


def check(condition, details):
    if not condition:
        raise RuntimeError(details)


def validate(table):
    if set(table) != EDGES:
        raise ValueError("expected exactly three named pair tables")
    for relation in table.values():
        for pair in relation:
            if len(pair) != 2 or any(type(x) is not int or x not in BITS for x in pair):
                raise ValueError("invalid ordered pair")


def brute(table):
    validate(table)
    return frozenset((x, y, z) for x, y, z in product(BITS, repeat=3)
                     if (x, y) in table["XY"] and (y, z) in table["YZ"] and (x, z) in table["XZ"])


def joined(table):
    return frozenset((x, y, z)
                     for x, y in table["XY"]
                     for next_y, z in table["YZ"]
                     if y == next_y and (x, z) in table["XZ"])


def review(table):
    direct = brute(table)
    check(direct == joined(table), ("independent join mismatch", table))
    return direct


def main():
    bad = {"XY": EQUAL, "YZ": EQUAL, "XZ": UNEQUAL}
    good = dict(bad, XZ=EQUAL)
    check(all(bad.values()) and review(bad) == frozenset(), "inconsistent closed loop")
    for edge in sorted(EDGES):
        relaxed = dict(bad)
        relaxed[edge] = ALL
        check(bool(review(relaxed)), ("unnecessary edge", edge))
    check(review(good) == frozenset(((0, 0, 0), (1, 1, 1))), "same-style examples")
    asymmetric = {"XY": {(0, 1)}, "YZ": {(1, 0)}, "XZ": {(0, 0)}}
    check(review(asymmetric) == frozenset(((0, 1, 0),)), "ordered pairs")
    check(review(dict(good, XZ=frozenset())) == frozenset(), "complete empty relation")
    print("closed loop: none; each edge relaxation permits a witness")
    print("all equal: 000 111; directed example: 010")
    invalid = 0
    for case in (
        {"XY": EQUAL, "YZ": EQUAL},
        dict(good, ZZ=EQUAL),
        dict(good, XY=frozenset(((0, 2),))),
        dict(good, XY=frozenset(((0,),))),
    ):
        try:
            review(case)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid relation passed")
    relations = tuple(frozenset(p for p, on in zip(PAIRS, flags) if on)
                      for flags in product((False, True), repeat=4))
    count = 0
    for xy, yz, xz in product(relations, repeat=3):
        review({"XY": xy, "YZ": yz, "XZ": xz})
        count += 1
    check((count, invalid) == (4096, 4), "incomplete coverage")
    print(f"independent complete candidate sets={count}; malformed inputs rejected={invalid}")


if __name__ == "__main__":
    main()
