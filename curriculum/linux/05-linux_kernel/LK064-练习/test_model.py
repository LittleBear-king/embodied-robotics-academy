import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
PUB = DATA["published"]
CARDS = DATA["cards"]


class Cases(unittest.TestCase):
    def test_fixed(self):
        reports = [assess(PUB, c) for c in CARDS]
        self.assertEqual([r["source"] for r in reports[:4]], ["match", "different", "different", "unknown"])
        self.assertTrue(all(r["same_value"] for r in reports))
        self.assertEqual([r["proof"] for r in reports],
                         ["supported"] + ["unresolved"] * 7)
        self.assertEqual([r["missing"] for r in reports[4:]],
                         [["acquire"], ["release"], ["write_before"], ["read_after"]])

    def test_linear_extensions_as_independent_reference(self):
        checked = 0
        orders = list(permutations("WSOR"))
        for before, after, kind_a, kind_b, src, value in product(
                (False, True), (False, True), ("plain", "release"), ("plain", "acquire"),
                (PUB, ["paper", "main", "face", 1, 7], None), (0, 1)):
            row = (CARDS[0] | dict(write_before=before, read_after=after, publisher=kind_a,
                                   consumer=kind_b, observed=src, signal=value, seen=value))
            # Paper legal completions; these are not hardware execution traces.
            possible = []
            for order in orders:
                if before and order.index("W") > order.index("S"):
                    continue
                if after and order.index("O") > order.index("R"):
                    continue
                if src == PUB and (kind_a, kind_b) == ("release", "acquire"):
                    if order.index("S") > order.index("O"):
                        continue
                possible.append(order)
            self.assertTrue(possible)
            result = assess(PUB, row)
            witness = any(o.index("R") < o.index("W") for o in possible)
            self.assertEqual(result["proof"], "unresolved" if witness else "supported")
            checked += 1
        self.assertEqual(checked, 96)

    def test_one_missing_premise_not_reversed_assertion(self):
        for row in CARDS[1:]:
            self.assertEqual(assess(PUB, row)["proof"], "unresolved")

    def test_every_identity_component(self):
        for i, value in enumerate(("later", "aux", "neck", 3, 8)):
            src = PUB[:]
            src[i] = value
            self.assertEqual(assess(PUB, CARDS[0] | {"observed": src})["source"], "different")

    def test_malformed(self):
        for d in ({"write_before": 1}, {"observed": ["paper", "main", "face", True, 7]},
                  {"publisher": "acquire"}, {"seen": 0}, {"seen": False}, {"extra": "x"}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(PUB, CARDS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(PUB, rows + [rows[0]])
        self.assertEqual(audit(PUB, rows), audit(PUB, reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
