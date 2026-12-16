"""Synthetic paper-announcement transition positions, fixed fixtures."""
import itertools
import json

EARLIEST, LATEST = 1, 6


def enumerate_candidates(records):
    return [
        k for k in range(EARLIEST, LATEST + 1)
        if all(mark is None or mark == ("old" if t < k else "new")
               for t, mark in records)
    ]


def interval(records):
    lo, hi = EARLIEST, LATEST
    for step, mark in records:
        if mark == "old":
            lo = max(lo, step + 1)
        elif mark == "new":
            hi = min(hi, step)
    return list(range(lo, hi + 1))


def main():
    cases = (
        ("no_evidence", ((2, None),), [1, 2, 3, 4, 5, 6]),
        ("gap", ((1, "old"), (2, None), (4, "new")), [2, 3, 4]),
        ("adjacent", ((2, "old"), (3, "new")), [3]),
        ("old_only", ((4, "old"),), [5, 6]),
        ("new_only", ((2, "new"),), [1, 2]),
        ("contradiction", ((4, "old"), (2, "new")), []),
        ("same_slot_conflict", ((3, "old"), (3, "new")), []),
        ("unordered", ((4, "new"), (1, "old"), (2, None)), [2, 3, 4]),
    )
    out = {}
    for name, records, expected in cases:
        if enumerate_candidates(records) != expected or interval(records) != expected:
            raise RuntimeError(name)
        out[name] = expected
    for labels in itertools.product((None, "old", "new"), repeat=5):
        records = tuple(enumerate(labels, start=1))
        if enumerate_candidates(records) != interval(records):
            raise RuntimeError(labels)
    print(json.dumps({"cases": out, "finite_crosscheck": 243}, sort_keys=True))


if __name__ == "__main__":
    main()
