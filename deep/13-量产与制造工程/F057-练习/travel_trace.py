"""Offline toy trace; no formal disposition or real identifiers."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Event:
    item: str
    sequence: int
    stage: str
    children: tuple[str, ...] = ()


RECORDS = (
    Event("duck-train-01", 1, "opened"),
    Event("duck-train-01", 2, "installed", ("joint-train-K",)),
    Event("duck-train-01", 3, "observed"),
    Event("duck-train-02", 1, "opened"),
    Event("duck-train-02", 2, "installed", ("joint-train-Q",)),
    Event("duck-train-02", 3, "observed"),
    Event("joint-train-K", 1, "assembled", ("raw-train-A", "raw-train-B")),
    Event("joint-train-Q", 1, "assembled", ("raw-train-A", "raw-train-C")),
    Event("raw-train-A", 1, "lot-record"),
    Event("raw-train-B", 1, "lot-record"),
    Event("raw-train-C", 1, "lot-record"),
)


def trace(root, rows=RECORDS):
    by_item = {}
    for r in rows:
        by_item.setdefault(r.item, []).append(r)
    paths, issues = [], []

    def walk(item, path):
        if item in path:
            issues.append(("cycle", path+(item,)))
            return
        current = path+(item,)
        stack = sorted(by_item.get(item, []), key=lambda r: r.sequence)
        if not stack:
            issues.append(("missing-transit", current))
            return
        expected = {1: ("opened", "installed", "observed"),
                    2: ("assembled",), 3: ("lot-record",)}[len(current)]
        if [r.sequence for r in stack] != list(range(1, len(expected)+1)):
            issues.append(("bad-sequence", current))
            return
        if tuple(r.stage for r in stack) != expected:
            issues.append(("bad-stage", current))
            return
        if any(row.children and row.stage not in ("installed", "assembled") for row in stack):
            issues.append(("wrong-stage-link", current))
            return
        linked = tuple(child for r in stack for child in r.children)
        if len(set(linked)) != len(linked):
            issues.append(("duplicate-link", current))
            return
        if (len(current) < 3 and not linked) or (len(current) == 3 and linked):
            issues.append(("wrong-level-link", current))
            return
        if len(current) == 3:
            paths.append(current)
        else:
            for child in linked:
                walk(child, current)

    walk(root, ())
    return tuple(paths), tuple(issues)


def affected(lot, roots, rows=RECORDS):
    confirmed, unknown = [], []
    for root in roots:
        paths, issues = trace(root, rows)
        if any(path[-1] == lot for path in paths):
            confirmed.append(root)
        elif issues:
            unknown.append(root)
    return tuple(confirmed), tuple(unknown)


class Test(unittest.TestCase):
    def test_three_level_paths_manual(self):
        self.assertEqual(trace("duck-train-01"), ((
            ("duck-train-01", "joint-train-K", "raw-train-A"),
            ("duck-train-01", "joint-train-K", "raw-train-B")), ()))
        self.assertEqual(trace("duck-train-02")[0][1][-1], "raw-train-C")

    def test_shared_lot_vs_separate_lot(self):
        roots = ("duck-train-01", "duck-train-02")
        self.assertEqual(affected("raw-train-A", roots), (roots, ()))
        self.assertEqual(affected("raw-train-B", roots), (roots[:1], ()))

    def test_missing_lot_does_not_become_clear(self):
        roots = ("duck-train-01", "duck-train-02")
        rows = tuple(r for r in RECORDS if r.item != "joint-train-Q")
        self.assertEqual(affected("raw-train-B", roots, rows), (roots[:1], roots[1:]))
        self.assertEqual(trace(roots[1], rows)[1][0][0], "missing-transit")

    def test_duplicate_stage_no_arbitrary_repair(self):
        rows = RECORDS+(RECORDS[1],)
        self.assertEqual(trace("duck-train-01", rows)[1][0][0], "bad-sequence")

    def test_links_must_belong_to_installation_and_not_repeat(self):
        moved = (replace(RECORDS[0], children=RECORDS[1].children),
                 replace(RECORDS[1], children=())) + RECORDS[2:]
        self.assertEqual(trace("duck-train-01", moved)[1][0][0], "wrong-stage-link")
        doubled = RECORDS[:1] + (replace(RECORDS[1], children=RECORDS[1].children*2),) + RECORDS[2:]
        self.assertEqual(trace("duck-train-01", doubled)[1][0][0], "duplicate-link")

    def test_cycle_rejected(self):
        rows = tuple(replace(r, children=("duck-train-01",)) if r.item == "joint-train-K" else r
                     for r in RECORDS)
        self.assertEqual(trace("duck-train-01", rows)[1][0][0], "cycle")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        roots = ("duck-train-01", "duck-train-02")
        for root in roots:
            print(root, trace(root))
        for lot in ("raw-train-A", "raw-train-B", "raw-train-C"):
            print(lot, affected(lot, roots))
