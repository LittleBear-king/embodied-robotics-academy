import itertools
import unittest
from model import decide, load


class ContractTests(unittest.TestCase):
    def test_fixed(self):
        data = load()
        a, b = [decide(data["contract"], dict(data["baseline"], **patch)) for patch in data["modes"].values()]
        self.assertEqual(a, ("paper-accepted", {"round":7, "id":"trial-A", "kind":"receipt", "count":4}))
        self.assertEqual(b, ("version", None))

    def test_contract_grid(self):
        d = load()
        candidates = [
            ("version", [("rb-v1", True), ("rb-v2", False), (None, False)]),
            ("round", [(7, True), (6, False), ("7", False)]),
            ("id", [("trial-A", True), ("", False), (None, False)]),
            ("verb", [("reflect", True), ("other", False), (None, False)]),
            ("unit", [("paper-count", True), ("other", False), (None, False)]),
            ("amount", [(0, True), (9, True), (-1, False), (10, False), (True, False), ("4", False), (4.0, False)]),
        ]
        for axes in itertools.product(*(values for key, values in candidates)):
            row = {key: v for (key, _), (v, valid) in zip(candidates, axes)}
            error = next((key for (key, _), (_, valid) in zip(candidates, axes) if not valid), None)
            want = (error, None) if error else ("paper-accepted", {"round":7, "id":"trial-A", "kind":"receipt", "count":row["amount"]})
            self.assertEqual(decide(d["contract"], row), want)

    def test_shape_and_receipt(self):
        d = load()
        base = d["baseline"]
        for row, wanted in [
            ({**base, "comment": "paper"}, "shape"),
            ({k:v for k,v in base.items() if k != "id"}, "shape"),
            ({**base, "version":None, "comment":"paper"}, "shape"),
            (dict(reversed(list(base.items()))), "paper-accepted"),
        ]:
            state, receipt = decide(d["contract"], row)
            self.assertEqual(state, wanted)
            self.assertEqual(receipt is None, wanted != "paper-accepted")

    def test_receipt_is_not_deduplication(self):
        d = load()
        two = [decide(d["contract"], d["baseline"]) for _ in range(2)]
        self.assertEqual(two[0], two[1])
        self.assertIsNot(two[0][1], two[1][1])
