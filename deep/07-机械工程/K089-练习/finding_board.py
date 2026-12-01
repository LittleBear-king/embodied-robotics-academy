"""Six fictitious mechanical findings. No device, manufacturing, or release path."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Item:
    key: str
    original_source: str
    fix_rev: str
    needed_kind: str
    risk: str


@dataclass(frozen=True)
class Review:
    key: str
    source: str
    revision: str
    kind: str
    supports: bool | None


ITEMS = (
    Item("F1-clearance", "drawing-input", "leg-r2", "geometry-oracle", "adjacent-sweep-not-proved"),
    Item("F2-backlash", "two-angle-trace", "leg-r2", "paired-angle", "tracking-loss-open"),
    Item("F3-load-line", "one-pose-sketch", "leg-r2", "moment-witness", "off-axis-load-unmeasured"),
    Item("F4-frame", "asset-export", "leg-r2", "frame-witness", "current-frame-unverified"),
    Item("F5-bom", "parts-table", "leg-r2", "count-compare", "manufacturing-not-evaluated"),
    Item("F6-fastener", "assembly-photo-card", "leg-r2", "section-review", "installation-path-unverified"),
)

REVIEWS = (
    Review("F1-clearance", "independent-geometry", "leg-r2", "geometry-oracle", True),
    Review("F2-backlash", "fresh-angle-card", "leg-r2", "paired-angle", False),
    Review("F4-frame", "second-origin", "leg-r1", "frame-witness", True),
    Review("F5-bom", "independent-count", "leg-r2", "count-compare", True),
    Review("F6-fastener", "assembly-photo-card", "leg-r2", "section-review", True),
)


def board(items, reviews):
    if len({i.key for i in items}) != len(items):
        raise ValueError("duplicate finding")
    outcome = {}
    for item in items:
        incoming = tuple(r for r in reviews if r.key == item.key)
        candidates = tuple(r for r in incoming if r.revision == item.fix_rev
                           and r.kind == item.needed_kind
                           and r.source != item.original_source and r.supports is not None)
        if any(r.supports is False for r in candidates):
            status = "reproduced-failure"
        elif candidates:
            status = "paper-rechecked"
        elif not incoming:
            status = "recheck-not-provided"
        elif all(r.revision != item.fix_rev for r in incoming):
            status = "wrong-revision"
        elif not any(r.source != item.original_source for r in incoming):
            status = "same-source-not-independent"
        else:
            status = "no-qualified-recheck"
        outcome[item.key] = item.fix_rev, status, item.risk
    return "PAPER_ONLY_NO_RELEASE", outcome


class Tests(unittest.TestCase):
    def test_six_independent_findings(self):
        scope, rows = board(ITEMS, REVIEWS)
        self.assertEqual(scope, "PAPER_ONLY_NO_RELEASE")
        self.assertEqual(tuple(v[1] for v in rows.values()),
                         ("paper-rechecked", "reproduced-failure", "recheck-not-provided",
                          "wrong-revision", "paper-rechecked", "same-source-not-independent"))

    def test_later_pass_does_not_overwrite_current_failure(self):
        extra = replace(REVIEWS[1], source="separate-angle-summary", supports=True)
        self.assertEqual(board(ITEMS, REVIEWS+(extra,))[1]["F2-backlash"][1],
                         "reproduced-failure")

    def test_original_failure_label_does_not_make_wrong_kind_evidence(self):
        wrong = Review("F3-load-line", "second", "leg-r2", "photo", True)
        self.assertEqual(board(ITEMS, REVIEWS+(wrong,))[1]["F3-load-line"][1],
                         "no-qualified-recheck")

    def test_rechecked_does_not_erase_residual_risk(self):
        self.assertEqual(board(ITEMS, REVIEWS)[1]["F1-clearance"],
                         ("leg-r2", "paper-rechecked", "adjacent-sweep-not-proved"))

    def test_missing_numeric_result_is_not_success(self):
        wrong = replace(REVIEWS[0], supports=None)
        self.assertEqual(board(ITEMS, (wrong,)+REVIEWS[1:])[1]["F1-clearance"][1],
                         "no-qualified-recheck")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        scope, rows = board(ITEMS, REVIEWS)
        print(scope)
        for name, row in rows.items():
            print(name, *row)
    else:
        unittest.main()
