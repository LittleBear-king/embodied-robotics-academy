import itertools
import unittest

from exit_audit import audit


class ClosingReview(unittest.TestCase):
    def test_grid(self):
        names = "ABC"
        for coverage in itertools.product((False, True), repeat=3):
            covered = {name for name, yes in zip(names, coverage) if yes}
            for phases in itertools.product(("none", "held", "released"), repeat=3):
                rows = []
                for name, phase in zip(names, phases):
                    if phase != "none":
                        rows.append(("r", name, "+"))
                    if phase == "released":
                        rows.append(("r", name, "-"))
                residual = tuple(name for name, phase in zip(names, phases) if phase == "held")
                expected = "residual" if residual else "closed" if all(coverage) else "coverage-missing"
                self.assertEqual(audit("r", covered, rows), (expected, residual, ()))

    def test_scope_and_history(self):
        rows = (("r", "A", "+"), ("old", "A", "-"), ("r", "B", "+"), ("r", "B", "-"))
        self.assertEqual(audit("r", set("ABC"), rows), ("residual", ("A",), ()))
        self.assertEqual(audit("r", {"A"}, (*rows, ("r", "A", "-"))), ("coverage-missing", (), ()))
        self.assertEqual(audit("r", set("ABC"), (*rows, ("r", "B", "-"), ("r", "A", "-"))),
                         ("history-contradiction", (), ("B",)))

    def test_order(self):
        markings = ("A+", "A-", "B+", "B-")
        for data in itertools.permutations(markings):
            rows = [("r", mark[0], mark[1]) for mark in data]
            outcome = audit("r", set("ABC"), rows)[0]
            correct = all(data.index(name+"+") < data.index(name+"-") for name in "AB")
            self.assertEqual(outcome == "closed", correct)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            audit("r", {"Z"}, [])


if __name__ == "__main__":
    unittest.main()
