import json
import unittest
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from model import adjudicate, review, unique_object


FIELDS = ("scope", "manifest", "content", "compatibility", "return_data")


class ReleaseExercise(unittest.TestCase):
    def test_frozen_inputs(self):
        data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        predicted = [
            ("paper-pass", "classroom-pass", [], []),
            ("foreign-scope", "refuse", ["scope"], []),
            ("readback-missing", "pending", [], ["content", "return_data"]),
            ("mixed", "refuse", ["compatibility"], ["content", "return_data"]),
            ("shared-data-conflict", "refuse", ["return_data"], []),
            ("other-manifest", "refuse", ["manifest"], []),
            ("no-evidence", "pending", [], list(FIELDS)),
        ]
        reports = review(data)
        self.assertEqual([(r["id"], r["classification"], r["rejected"], r["unknown"]) for r in reports], predicted)
        self.assertTrue(all(r["permits_real_action"] is False for r in reports))

    def test_combinatorial_set_oracle(self):
        tally = Counter()
        for count in range(6):
            for failures in combinations(FIELDS, count):
                remainder = tuple(k for k in FIELDS if k not in failures)
                for n in range(len(remainder) + 1):
                    for gaps in combinations(remainder, n):
                        row = {k: "match" for k in FIELDS}
                        row.update(dict.fromkeys(failures, "mismatch"))
                        row.update(dict.fromkeys(gaps, "unknown"))
                        report = adjudicate({"id":"oracle", **row})
                        self.assertEqual(tuple(report["rejected"]), failures)
                        self.assertEqual(tuple(report["unknown"]), gaps)
                        status = ("classroom-pass", "pending", "refuse")[max(bool(n), 2*bool(count))]
                        tally[report["classification"]] += 1
                        self.assertEqual(report["classification"], status)
                        self.assertIs(report["permits_real_action"], False)
        self.assertEqual(tally, {"classroom-pass":1, "pending":31, "refuse":211})

    def test_reorder_preserves_per_card_decision(self):
        data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        self.assertEqual(review(data)[::-1], review(data[::-1]))

    def test_bad_inputs_raise(self):
        valid = {"id":"example", **dict.fromkeys(FIELDS,"match")}
        invalid = [None, [2], [valid, valid], [{**valid, "excess":"match"}],
                   [{**valid,"id":""}], [{**valid,"scope":False}], [{**valid,"scope":"pass"}]]
        for value in invalid:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    review(value)
        with self.assertRaises(ValueError):
            json.loads('{"x":1,"x":2}', object_pairs_hook=unique_object)

    def test_unknown_does_not_rewrite_true_negative(self):
        for base in product(("match","mismatch","unknown"), repeat=4):
            row = {"id":"step", **dict(zip(FIELDS, ("mismatch",*base)))}
            r = adjudicate(row)
            row["scope"] = "match"
            fixed = adjudicate(row)
            self.assertEqual(r["classification"], "refuse")
            self.assertEqual(r["rejected"], ["scope",*fixed["rejected"]])
            self.assertEqual(r["unknown"], fixed["unknown"])
