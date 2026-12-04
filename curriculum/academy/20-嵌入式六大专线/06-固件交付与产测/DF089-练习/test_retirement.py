from dataclasses import replace
from itertools import permutations, product
import unittest

from retirement import Evidence, assess

SLOTS = (("distribution", "paper-catalog"), ("acceptance", "paper-target"),
         ("signing", "paper-role"), ("archive", "paper-bundle"))
DONE = ("unlisted", "reject_observed", "retired_verified", "retained_restricted")
ROWS = tuple(Evidence(f"event-{i}", "synthetic-rel", 2, lane, target, status)
             for i, ((lane, target), status) in enumerate(zip(SLOTS, DONE)))


class RetirementTests(unittest.TestCase):
    def test_all_four_separate_and_order_independent(self):
        foreign = replace(ROWS[1], event="old-epoch", epoch=1)
        for records in permutations((*ROWS, ROWS[0], foreign)):
            self.assertEqual(assess("synthetic-rel", 2, SLOTS, records), (
                "ready_for_review", tuple(sorted((lane, target, status)
                                                 for (lane, target), status in zip(SLOTS, DONE))),
                1, ("old-epoch",),
            ))

    def test_not_unlisted_everywhere(self):
        extra = ("distribution", "paper-cache")
        status, *details = assess("synthetic-rel", 2, (*SLOTS, extra), ROWS)
        self.assertEqual(status, "hold")
        self.assertIn((*extra, "missing"), details[0])

    def test_announcement_and_wrong_kind_are_not_proof(self):
        sent = replace(ROWS[1], status="announcement")
        self.assertEqual(assess("synthetic-rel", 2, SLOTS, (ROWS[0], sent, *ROWS[2:]))[0], "hold")
        with self.assertRaises(ValueError):
            assess("synthetic-rel", 2, SLOTS, (replace(ROWS[1], status="unlisted"),))

    def test_conflicts_have_no_latest_winner(self):
        with self.assertRaises(ValueError):
            assess("synthetic-rel", 2, SLOTS, (ROWS[0], replace(ROWS[0], status="active")))
        conflicting = replace(ROWS[0], event="other", status="active")
        matrix = assess("synthetic-rel", 2, SLOTS, (*ROWS, conflicting))
        self.assertEqual(matrix[0], "hold")
        self.assertIn((*SLOTS[0], "conflicting"), matrix[1])

    def test_bad_or_missing_lifecycle_scope(self):
        for epoch, plan in ((True, SLOTS), (2, SLOTS[:-1]), (2, (*SLOTS, SLOTS[0]))):
            with self.subTest(epoch=epoch, plan=plan), self.assertRaises(ValueError):
                assess("synthetic-rel", epoch, plan, ROWS)

    def test_independent_inventory_grid(self):
        count = 0
        for codes in product((0, 1, 2), repeat=4):
            events = tuple(replace(r, status="announcement" if c == 1 else r.status)
                           for r, c in zip(ROWS, codes) if c != 0)
            state, matrix, duplicate, rejected = assess("synthetic-rel", 2, SLOTS, events)
            self.assertEqual(state, "ready_for_review" if codes == (2, 2, 2, 2) else "hold")
            self.assertEqual(matrix, tuple(sorted(
                (lane, target, ("missing", "announcement", status)[c])
                for (lane, target), c, status in zip(SLOTS, codes, DONE))))
            self.assertEqual((duplicate, rejected), (0, ()))
            count += 1
        self.assertEqual(count, 81)


if __name__ == "__main__":
    unittest.main(verbosity=2)
