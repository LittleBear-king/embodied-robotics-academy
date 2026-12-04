import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, records


DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
C = DATA["contract"]
CARDS = DATA["cards"]


class Cases(unittest.TestCase):
    def test_fixed_cards(self):
        expected = [([7, 7], "within"), ([7, 7], "within"), ([7, 7], "within"),
                    ([7, 10], "straddles"), ([9, 11], "late"), (None, "no_endpoints"),
                    ([0, 3], "within")]
        for card, wanted in zip(CARDS[:-1], expected, strict=True):
            value = assess(C, records(C, card))
            self.assertEqual((value["total"], value["state"]), wanted)
        with self.assertRaises(ValueError):
            assess(C, records(C, CARDS[-1]))

    def test_attribution(self):
        a, b, c = (assess(C, records(C, card)) for card in CARDS[:3])
        self.assertEqual((a["adjacent"]["running"], b["adjacent"]["running"]), ([3, 3], [1, 1]))
        self.assertEqual(c["absent"], ["runnable"])
        self.assertIsNone(c["adjacent"]["running"])

    def test_finite_worlds(self):
        windows = [(a, b) for a in range(4) for b in range(a, 4)]
        checked = 0
        subset = ("irq", "offer", "runnable", "read")
        for w in product(windows, repeat=len(subset)):
            r = records(C, {"stages": dict(zip(subset, map(list, w), strict=True))})
            worlds = [x for x in product(*(range(a, b + 1) for a, b in w))
                      if all(i <= j for i, j in zip(x, x[1:]))]
            if not worlds:
                with self.assertRaises(ValueError):
                    assess(C, r)
            else:
                out = assess(C, r)
                for key, values in (
                        ("total", [x[3] - x[0] for x in worlds]),
                        ("runnable", [x[2] - x[1] for x in worlds])):
                    got = out[key] if key == "total" else out["adjacent"][key]
                    self.assertEqual(got, [min(values), max(values)])
            checked += 1
        self.assertEqual(checked, 10000)

    def test_identity_rejects_each_component(self):
        for i, v in enumerate(("foreign", "clock-B", "other", 1, "r2")):
            r = records(C, CARDS[0])
            r[0]["key"][i] = v
            with self.assertRaises(ValueError):
                assess(C, r)

    def test_duplicate_malformed_and_no_mutation(self):
        r = records(C, CARDS[0])
        frozen = deepcopy(r)
        with self.assertRaises(ValueError):
            assess(C, r + [r[0]])
        for v in ([3, 2], [False, 1], [0, 1, 2], [-1, 0]):
            bad = deepcopy(r)
            bad[0]["interval"] = v
            with self.assertRaises(ValueError):
                assess(C, bad)
        self.assertEqual(assess(C, reversed(r)), assess(C, r))
        self.assertEqual(r, frozen)

    def test_no_attribution_from_no_evidence(self):
        r = records(C, {"stages": {"offer": [2, 2], "read": [4, 4]}})
        out = assess(C, r)
        self.assertEqual(out["state"], "no_endpoints")
        self.assertIsNone(out["total"])


if __name__ == "__main__":
    unittest.main()
