import unittest
from pages import fixture, review

class PageExercise(unittest.TestCase):
    def test_sample_replies(self):
        expected = {
            "one_page": ("split", ((0, 2, 5, "yes"),)),
            "ends_at_boundary": ("split", ((0, 14, 16, "yes"),)),
            "cross_boundary": ("split", ((0, 14, 16, "yes"), (1, 0, 1, "no"))),
            "unknown": ("split", ((2, 0, 1, "unobserved"),)),
            "different_space": ("split", ((0, 2, 5, "no"),)),
            "different_epoch": ("split", ((0, 2, 5, "no"),)),
            "missing_snapshot": ("no-snapshot", ()),
            "conflicting_snapshot": ("ambiguous-snapshot", ()),
            "empty": ("empty", ()),
            "last_byte": ("split", ((3, 15, 16, "yes"),)),
            "overflow": ("invalid-range", ()),
            "negative": ("invalid-range", ()),
        }
        data = fixture()
        self.assertEqual(set(expected), set(data["samples"]))
        for key, sample in data["samples"].items():
            with self.subTest(key=key):
                self.assertEqual(review(data, sample), expected[key])

    def test_partition_conserves_bytes(self):
        data = fixture()
        for addr in range(data["limit"]):
            for length in range(1, data["limit"] - addr + 1):
                status, parts = review(data, ("paper-a", "one", addr, length))
                self.assertEqual(status, "split")
                actual = [16 * p + x for p, lo, hi, _ in parts for x in range(lo, hi)]
                self.assertEqual(actual, list(range(addr, addr + length)))
