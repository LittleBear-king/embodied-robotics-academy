from collections import Counter
from itertools import product
import unittest

from model import review

TARGET = dict(version="A", path="p", digest="d", anchor="a", kind="rule",
              scope="normal", claim="sealed")


class Review(unittest.TestCase):
    def test_version_and_kind_not_refutation(self):
        result = review(TARGET, [{**TARGET, "version": "B", "polarity": "+"},
                                 {**TARGET, "kind": "report", "polarity": "-"}])
        self.assertEqual(result, dict(status="unproven", accepted=[],
                                      rejected={1: ["version"], 2: ["kind"]}))

    def test_scope_counterfactual(self):
        pos = {**TARGET, "polarity": "+"}
        neg = {**TARGET, "polarity": "-", "scope": "unknown"}
        self.assertEqual(review(TARGET, [neg])["status"], "unproven")
        self.assertEqual(review(TARGET, [{**neg, "scope": "normal"}])["status"], "refute")
        self.assertEqual(review(TARGET, [neg, pos])["status"], "support")

    def test_order_and_duplication(self):
        pos = {**TARGET, "polarity": "+"}
        neg = {**TARGET, "polarity": "-"}
        for rows in ([pos, neg], [neg, pos], [pos, pos, neg, pos]):
            self.assertEqual(review(TARGET, rows)["status"], "conflict")

    def test_do_not_stitch_or_drop_reasons(self):
        p = {**TARGET, "path": "elsewhere", "polarity": "+"}
        a = {**TARGET, "anchor": "elsewhere", "polarity": "+"}
        self.assertEqual(review(TARGET, [p, a])["status"], "unproven")
        both = {**p, "anchor": "elsewhere"}
        self.assertEqual(review(TARGET, [both])["rejected"], {1: ["path", "anchor"]})

    def test_record_shape_and_mark(self):
        missing = {k: v for k, v in TARGET.items() if k != "digest"}
        for row in ({**missing, "polarity": "+"}, {**TARGET, "polarity": "maybe"},
                    {**TARGET, "polarity": "+", "digest": ""}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                review(TARGET, [row])

    def test_independent_mask_truth_table(self):
        variants = [{k: (v if mask & (1 << n) else "mismatch")
                     for n, (k, v) in enumerate(TARGET.items())} for mask in range(128)]
        expect = {(False, False): "unproven", (True, False): "support",
                  (False, True): "refute", (True, True): "conflict"}
        counts = Counter()
        for (m, sign), (n, other) in product(product(range(128), "+-"), repeat=2):
            marks = ([sign] if m == 127 else []) + ([other] if n == 127 else [])
            desired = expect[("+" in marks, "-" in marks)]
            result = review(TARGET, [{**variants[m], "polarity": sign},
                                     {**variants[n], "polarity": other}])
            self.assertEqual(result["status"], desired)
            counts[result["status"]] += 1
        self.assertEqual(counts, dict(unproven=64516, support=509, refute=509, conflict=2))


if __name__ == "__main__":
    unittest.main()
