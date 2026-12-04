from itertools import permutations, product
import unittest

from digest import Record, draft, BUCKETS

KEYS = ("fake-0", "fake-1", "fake-2", "fake-3", "fake-4", "fake-5")
ROWS = tuple(Record(k, state) for k, state in zip(KEYS, ("usual", "usual", "alert", "alert")))


class DigestTests(unittest.TestCase):
    def test_frozen_table_has_only_approved_keys(self):
        for order in permutations(ROWS):
            payload = draft(KEYS, order, 2)
            self.assertEqual(payload, ("candidate", (("usual", 2), ("alert", 2), ("unseen", 2))))
            self.assertFalse(any(k in repr(payload) for k in KEYS))

    def test_suppress_whole_and_do_not_return_total(self):
        for rows, threshold in [(ROWS, 3), (ROWS[:-1], 2), ((), 1),
                                (tuple(Record(k, "usual") for k in KEYS), 1)]:
            with self.subTest(rows=rows, threshold=threshold):
                self.assertEqual(draft(KEYS, rows, threshold), ("suppressed", ()))

    def test_invalid_or_replayed_positions_rejected(self):
        for plan, rows, count in [
            (KEYS + (KEYS[0],), ROWS, 2),
            (KEYS, ROWS + (ROWS[0],), 2),
            (KEYS, ROWS + (Record("external", "alert"),), 2),
            (KEYS, ROWS + (Record("fake-5", "unseen"),), 2),
            (KEYS, ROWS, True),
            (KEYS, ROWS, 0),
        ]:
            with self.subTest(plan=plan, rows=rows, count=count), self.assertRaises(ValueError):
                draft(plan, rows, count)

    def test_independent_grid(self):
        count = 0
        for states, floor in product(product((0, 1, 2), repeat=6), (1, 2, 3)):
            n_usual = states.count(0)
            n_alert = states.count(1)
            n_missing = states.count(2)
            rows = tuple(Record(k, ("usual", "alert")[s]) for k, s in zip(KEYS, states) if s != 2)
            expected = (("candidate", tuple(zip(BUCKETS, (n_usual, n_alert, n_missing))))
                        if min(n_usual, n_alert, n_missing) >= floor else ("suppressed", ()))
            self.assertEqual(draft(KEYS, rows, floor), expected)
            count += 1
        self.assertEqual(count, 2187)


if __name__ == "__main__":
    unittest.main(verbosity=2)
