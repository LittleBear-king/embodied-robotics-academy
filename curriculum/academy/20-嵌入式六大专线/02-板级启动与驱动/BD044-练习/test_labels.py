import itertools
import unittest

from labels import classify


class LabelReview(unittest.TestCase):
    def test_matrix(self):
        table = {"P": {None: "unknown", "A": "matches", "N": "differs"},
                 "D": {None: "unknown", "A": "matches", "N": "differs"},
                 "F": {None: "unknown", "A": "differs", "N": "matches"}}
        for first, data, end, payload in itertools.product((None, "A", "N"), (None, "A", "N"),
                                                          (None, "A", "N"), (False, True)):
            roles = tuple((role, table[role][value]) for role, value in zip("PDF", (first, data, end)))
            if "differs" in [value for _, value in roles]:
                expected = "phase-discrepancy"
            elif "unknown" in [value for _, value in roles]:
                expected = "phase-unverified"
            elif payload:
                expected = "paper-supported"
            else:
                expected = "payload-unverified"
            self.assertEqual(classify(first, data, end, payload), (expected, roles))

    def test_same_label(self):
        self.assertEqual(classify("A", "A", "N", True)[0], "paper-supported")
        self.assertEqual(classify("N", "A", "N", True)[0], "phase-discrepancy")

    def test_coverage(self):
        self.assertEqual(classify("A", "A", "N", False)[0], "payload-unverified")
        self.assertEqual(classify(None, "N", "N", True),
                         ("phase-discrepancy", (("P", "unknown"), ("D", "differs"), ("F", "matches"))))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            classify("A", "absent?", "N", True)
        with self.assertRaises(ValueError):
            classify("A", "A", "N", 1)


if __name__ == "__main__":
    unittest.main()
