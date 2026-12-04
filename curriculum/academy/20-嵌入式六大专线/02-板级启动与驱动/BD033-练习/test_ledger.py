import itertools
import unittest

from ledger import unwind, terminal

NAMES = "ABC"


class LedgerReview(unittest.TestCase):
    def test_independent_grid(self):
        for n, fault in itertools.product(range(4), (None, *NAMES)):
            active = [name for index, name in enumerate(NAMES) if index < n]
            blocking = None if fault not in active else NAMES.index(fault)
            attempts = tuple(name for i, name in reversed(list(enumerate(active)))
                             if blocking is None or i >= blocking)
            done = tuple(name for name in attempts if name != fault)
            outstanding = tuple(name for name in active if name not in done)
            self.assertEqual(unwind(n, fault), (attempts, done, outstanding))

    def test_boundaries(self):
        self.assertEqual(unwind(0, "A"), ((), (), ()))
        self.assertEqual(unwind(2), (("B", "A"), ("B", "A"), ()))
        self.assertEqual(unwind(3, "B"), (("C", "B"), ("C",), ("A", "B")))
        self.assertEqual(unwind(3, "C"), (("C",), (), ("A", "B", "C")))

    def test_success_guard(self):
        self.assertEqual(terminal(3, True, None), ("established", (), (), ("A", "B", "C")))
        self.assertEqual(terminal(3, False, None), ("failed-clean", ("C", "B", "A"), ("C", "B", "A"), ()))
        self.assertEqual(terminal(3, False, "B")[0], "failed-open")
        with self.assertRaises(ValueError):
            terminal(2, True, None)

    def test_invalid(self):
        for n, failure in ((True, None), (-1, None), (4, "A"), (2, "unknown")):
            with self.assertRaises(ValueError):
                unwind(n, failure)


if __name__ == "__main__":
    unittest.main()
