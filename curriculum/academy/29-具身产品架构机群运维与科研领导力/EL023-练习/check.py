"""Finite classroom model: labels on folded paper geometry cards."""
from itertools import product

OLD = tuple((i, n, None) for i, n in product(("A", "B"), range(3)))
NEW = tuple((i, n, mark) for i, n, mark in product(("A", "B"), range(3), ("dot", "ring")))

def read(reader, row):
    key, n, mark = row
    if reader == "old":
        return (key, n, None)
    if reader == "new":
        return (key, n, "unknown" if mark is None else mark)
    if reader == "strict":
        return None if mark is None else (key, n, mark)
    raise ValueError(reader)

def basic(row):
    return row[:2]

def counts(domain, reader, question):
    accepted = 0
    held = 0
    for row in domain:
        converted = read(reader, row)
        if converted is not None:
            accepted += 1
            held += question(row) == question(converted)
    return (accepted, held)

def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("old writer rows", len(OLD), 6)
check("new writer rows", len(NEW), 12)
check("old -> old basic", counts(OLD, "old", basic), (6, 6))
check("old -> new basic", counts(OLD, "new", basic), (6, 6))
check("old -> strict basic", counts(OLD, "strict", basic), (0, 0))
check("new -> old basic", counts(NEW, "old", basic), (12, 12))
check("new -> new full", counts(NEW, "new", lambda x: x), (12, 12))
check("new -> old full", counts(NEW, "old", lambda x: x), (12, 0))
check("new variants collapse", read("old", ("A", 2, "dot")) == read("old", ("A", 2, "ring")), True)
check("old zero preserved", read("new", ("B", 0, None)), ("B", 0, "unknown"))
check("old absence does not default to dot", read("new", ("A", 1, None))[2], "unknown")
check("strict witness refuses absent mark", read("strict", ("A", 1, None)), None)
