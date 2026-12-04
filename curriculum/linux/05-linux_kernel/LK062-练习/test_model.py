import json
import unittest
from collections import Counter
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


ROWS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        pairs = [(1, True, 0), (2, True, 0), (2, True, 0),
                 (2, True, 1), (1, False, 1), (1, True, 0)]
        for row, expect in zip(ROWS, pairs, strict=True):
            got = assess(row)
            self.assertEqual((got["value"], got["complete"], got["rejected"]), expect)

    def test_plain_reference_by_dependency_path(self):
        paths = set(permutations("AABBCC"))
        count = 0
        histogram = Counter()
        for turns in paths:
            location = {a: [i for i, letter in enumerate(turns) if letter == a] for a in "ABC"}
            writers = {indices[1]: indices[0] for indices in location.values()}
            chain = 0
            lookup = max(writers)
            while lookup >= 0:
                chain += 1
                lookup = max((end for end in writers if end < writers[lookup]), default=-1)
            got = assess(dict(id="paper", actors=list("ABC"), initial=21,
                              policy="plain", turns="".join(turns)))
            self.assertTrue(got["complete"])
            self.assertEqual(got["value"] - 21, chain)
            histogram[chain] += 1
            count += 1
        self.assertEqual(count, 90)
        self.assertEqual(set(histogram), {1, 2, 3})

    def test_fetch_prefix_264_cases(self):
        n = 0
        for start, seq in product(range(11), permutations("ABC")):
            for keep in (0, 1, 2, 3):
                got = assess(dict(id="F", actors=list("ABC"), initial=start,
                                  policy="fetch", turns="".join(seq[:keep])))
                self.assertEqual(got["value"] - start, keep)
                self.assertEqual(got["complete"], keep == 3)
                n += 1
        self.assertEqual(n, 264)

    def test_cas_retry_changes_no_value(self):
        bad = assess(ROWS[4])
        good = assess(ROWS[3])
        self.assertEqual(bad["outcomes"], ["load", "load", "commit", "reject"])
        self.assertEqual((bad["value"], bad["done"]), (1, ["A"]))
        self.assertEqual(good["outcomes"][-2:], ["load", "commit"])

    def test_malformed_rejected(self):
        for d in ({"actors": ["A", "A"]}, {"turns": "AX"}, {"initial": True},
                  {"policy": "kernel"}, {"turns": "AAAB"}, {"extra": False}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(ROWS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(ROWS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, ROWS)


if __name__ == "__main__":
    unittest.main()
