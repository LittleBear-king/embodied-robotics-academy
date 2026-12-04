import itertools
import unittest

from life import audit


def rows(text):
    tokens = text.split()
    return [("r", sign[0], sign[1], True) for sign in tokens]


class LifecycleReview(unittest.TestCase):
    def test_order_oracle(self):
        expected = ("A+", "B+", "C+", "C-", "B-", "A-")
        for sequence in itertools.permutations(expected):
            valid, active = audit("r", rows(" ".join(sequence)))
            self.assertEqual(valid, sequence == expected)
            if valid:
                self.assertEqual(active, ())

    def test_rollback_prefixes(self):
        for length in range(4):
            prefix = "ABC"[:length]
            order = [f"{item}+" for item in prefix]
            order.extend(f"{item}-" for item in reversed(prefix))
            self.assertEqual(audit("r", rows(" ".join(order))), (True, ()))
        self.assertEqual(audit("r", rows("A+ B+ C- B- A-")), (False, ()))
        self.assertEqual(audit("r", rows("A+ A- A+ A-")), (False, ()))

    def test_unconfirmed_and_scope(self):
        acquired = rows("A+ B+ C+")
        self.assertEqual(audit("r", (*acquired, ("old", "C", "-", True),
                                    ("r", "C", "-", False), *rows("B-"))),
                         (False, ("A", "B", "C")))
        self.assertEqual(audit("r", (*acquired, ("r", "C", "-", False))),
                         (True, ("A", "B", "C")))
        self.assertEqual(audit("r", (*acquired, *rows("C-"))), (True, ("A", "B")))

    def test_bad_data(self):
        with self.assertRaises(ValueError):
            audit("r", [("r", "X", "-", True)])


if __name__ == "__main__":
    unittest.main()
