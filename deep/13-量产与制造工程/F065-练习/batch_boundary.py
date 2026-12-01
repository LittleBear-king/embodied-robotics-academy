"""Fictional coverage analysis; no actual quarantine, disposition, or notifications."""
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Unit:
    seq: int
    lot: str | None


UNITS = tuple(Unit(i, None if i in (7, 11) else "suspect-r" if i in (4, 6, 8, 10) else "other")
              for i in range(1, 13))


def classify(rows=UNITS, last_good=3, first_restored=9, scope=range(1, 13)):
    if last_good >= first_restored or last_good not in scope or first_restored not in scope:
        raise ValueError("invalid independent witness interval")
    by_seq = {r.seq: r for r in rows}
    if len(by_seq) != len(rows) or set(by_seq) - set(scope):
        raise ValueError("duplicate or out-of-scope identity")
    window = tuple(i for i in scope if last_good < i < first_restored)
    unknown = tuple(i for i in scope if i not in by_seq or by_seq[i].lot is None)
    linked = tuple(i for i in scope if i in by_seq and by_seq[i].lot == "suspect-r")
    process_only = tuple(i for i in window if i not in linked and i not in unknown)
    outside_review = tuple(i for i in scope if i not in window and (i in linked or i in unknown))
    not_indicated = tuple(i for i in scope if i not in window and i not in linked and i not in unknown)
    return {
        "time_envelope": window, "confirmed_lineage_link_not_defect": linked,
        "time_only": process_only, "unresolved_lineage": unknown,
        "escape_review_if_time_only": outside_review,
        "no_indication_in_frozen_training_scope": not_indicated,
        "training_only_no_disposition": True,
    }


class Test(unittest.TestCase):
    def test_independent_witness_interval_and_unknown(self):
        r = classify()
        self.assertEqual(r["time_envelope"], (4, 5, 6, 7, 8))
        self.assertEqual(r["confirmed_lineage_link_not_defect"], (4, 6, 8, 10))
        self.assertEqual(r["time_only"], (5,))
        self.assertEqual(r["unresolved_lineage"], (7, 11))

    def test_two_escape_kinds_and_scope_boundaries(self):
        r = classify()
        self.assertEqual(r["escape_review_if_time_only"], (10, 11))
        self.assertEqual(r["no_indication_in_frozen_training_scope"], (1, 2, 3, 9, 12))
        self.assertTrue(r["training_only_no_disposition"])

    def test_missing_row_is_still_counted_unknown(self):
        r = classify(tuple(u for u in UNITS if u.seq != 12))
        self.assertEqual(r["unresolved_lineage"], (7, 11, 12))
        self.assertEqual(r["escape_review_if_time_only"], (10, 11, 12))

    def test_bad_witness_or_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            classify(last_good=9, first_restored=3)
        with self.assertRaises(ValueError):
            classify(UNITS+(UNITS[0],))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for k, v in classify().items():
            print(k, v)
