"""Synthetic geometry catalogue; no database or external I/O."""
from itertools import product

SOURCE = (("A", 1, 0), ("A", 2, 2), ("B", 1, 1))
REVIEWS = (("A", 1, "first"), ("A", 2, "second"), ("B", 1, "third"))

def split(rows, links):
    keys = [(k, r) for k, r, _ in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate revision")
    if any((k, r) not in keys for k, r, _ in links):
        raise ValueError("unbound note")
    return tuple(sorted({k for k, _, _ in rows})), tuple(sorted(rows)), tuple(sorted(links))

def reunion(catalogue, revisions):
    if any(k not in catalogue for k, _, _ in revisions):
        raise ValueError("unbound catalogue item")
    return tuple(sorted(revisions))

def possibilities(total):
    return [xs for xs in product(range(total + 1), repeat=2) if sum(xs) == total]

def check(name, actual, expected):
    if actual != expected:
        raise AssertionError(f"{name}: {actual!r} != {expected!r}")
    print(f"{name}: {actual}")

catalogue, revisions, notes = split(SOURCE, REVIEWS)
check("stable catalogue keys", catalogue, ("A", "B"))
check("three revisions remain", len(revisions), 3)
check("old view reconstructed", reunion(catalogue, revisions), SOURCE)
check("notes retain full revision", notes, REVIEWS)
check("same revision number across items", [row for row in revisions if row[1] == 1], [("A", 1, 0), ("B", 1, 1)])
check("zero distinct from no split evidence", revisions[0], ("A", 1, 0))
check("split of two is not determined", possibilities(2), [(0, 2), (1, 1), (2, 0)])
check("zero total gives one split by nonnegativity", possibilities(0), [(0, 0)])
check("row count survives wrong manual relabeling",
      len(revisions) == len((("A", 1, 2), ("A", 2, 0), ("B", 1, 1))), True)
check("keyed values expose wrong relabeling",
      revisions == (("A", 1, 2), ("A", 2, 0), ("B", 1, 1)), False)
for label, thunk in [
    ("duplicate revision rejected", lambda: split(SOURCE + (("A", 2, 8),), REVIEWS)),
    ("unbound review rejected", lambda: split(SOURCE, REVIEWS + (("B", 2, "none"),))),
    ("unbound catalogue rejected", lambda: reunion(("A",), revisions)),
]:
    try:
        thunk()
    except ValueError:
        print(label)
    else:
        raise AssertionError(label)
