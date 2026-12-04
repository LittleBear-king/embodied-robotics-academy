from dataclasses import replace
from itertools import permutations, product
import unittest

from rework import Event, summarize

A, B = ("plant-east", "042", 1), ("plant-west", "042", 1)
C = ("plant-east", "042", 2)


def event(eid, subject, family, episode, kind, tick):
    return Event(eid, subject, family, episode, kind, tick)


class ReworkTests(unittest.TestCase):
    def test_one_link_and_two_alias_traps(self):
        entries = (
            event("01", A, "link", 1, "open", 1),
            event("02", A, "link", 1, "recover", 3),
            event("03", B, "link", 1, "open", 4),
            event("04", C, "link", 1, "open", 5),
            event("05", A, "link", 2, "open", 7),
            event("06", A, "timing", 1, "open", 6),
        )
        for given in permutations(entries):
            outcome = summarize(given, {}, 8, 4)
            self.assertEqual(outcome, ({(A, "link", 1): ("recurrence", 4)}, 0))
        self.assertEqual(summarize(entries + (entries[0],), {}, 8, 4)[1], 1)

    def test_followup_and_late_case(self):
        entries = (
            event("01", A, "link", 1, "open", 1),
            event("02", A, "link", 1, "recover", 2),
            event("03", A, "link", 2, "open", 8),
        )
        label = (A, "link", 1)
        self.assertEqual(summarize(entries, {}, 9, 4)[0][label], ("unknown", None))
        self.assertEqual(summarize(entries, {(A, "link"): 6}, 9, 4)[0][label],
                         ("none_observed", None))
        self.assertEqual(summarize(entries, {(A, "link"): 5}, 9, 4)[0][label],
                         ("unknown", None))

    def test_first_witness_not_every_attempt(self):
        rows = [event("01", A, "link", 1, "open", 0),
                event("02", A, "link", 1, "recover", 1),
                event("03", A, "link", 2, "open", 3),
                event("04", A, "link", 2, "recover", 4),
                event("05", A, "link", 3, "open", 5)]
        self.assertEqual(summarize(rows, {}, 9, 5)[0],
                         {(A, "link", 1): ("recurrence", 2),
                          (A, "link", 2): ("recurrence", 1)})

    def test_reject_ledger_errors(self):
        x = event("01", A, "link", 1, "open", 1)
        y = event("02", A, "link", 1, "recover", 2)
        for rows in [(x, replace(x, tick=2)), (y,), (x, replace(y, tick=1)),
                     (x, replace(y, kind="open", episode=2)),
                     (x, y, replace(x, eid="04", tick=3)), (replace(x, tick=True),)]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(rows, {}, 8, 4)
        for follow in ({(A, "link"): 9}, {(A, "link"): True}):
            with self.subTest(follow=follow), self.assertRaises(ValueError):
                summarize((x, y), follow, 8, 4)

    def test_independent_window_grid(self):
        count = 0
        for close, reopening, cover, delay in product(range(1, 7), repeat=4):
            if reopening <= close:
                continue
            rows = (
                event("x", A, "link", 1, "open", 0),
                event("y", A, "link", 1, "recover", close),
                event("z", A, "link", 2, "open", reopening),
            )
            slots = list(range(close + 1, close + delay + 1))
            if reopening in slots:
                expected = "recurrence", slots.index(reopening) + 1
            elif all(t <= cover for t in slots):
                expected = "none_observed", None
            else:
                expected = "unknown", None
            self.assertEqual(summarize(rows, {(A, "link"): cover}, 6, delay)[0]
                             [(A, "link", 1)], expected)
            count += 1
        self.assertEqual(count, 540)


if __name__ == "__main__":
    unittest.main(verbosity=2)
