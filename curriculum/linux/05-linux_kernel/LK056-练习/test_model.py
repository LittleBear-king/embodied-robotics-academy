import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class ModelTest(unittest.TestCase):
    def test_known_cards(self):
        expected = [("ok", 7), ("late", 8), ("forbidden", None),
                    ("forbidden", None), ("ok", 7), ("unresolved", None)]
        self.assertEqual(audit(CARDS), {
            row["id"]: {"state": state, "end": end}
            for row, (state, end) in zip(CARDS, expected, strict=True)
        })

    def test_budget_grid_via_unit_tokens(self):
        count = 0
        for src, delay, wait, seal, budget, route in product(
                range(2), range(3), (None, 0, 1, 2), range(1, 4),
                range(6), ("bh", "thread")):
            row = dict(id="X", source=src, start=src + delay, wait=wait,
                       seal=seal, deadline=src + budget, route=route)
            got = assess(row)
            count += 1
            if route == "bh" and wait is not None:
                self.assertEqual(got, {"state": "forbidden", "end": None})
                continue
            timeline = ["queue"] * delay
            if wait is not None:
                timeline.extend(["wait"] * wait)
            timeline.extend(["seal"] * seal)
            self.assertEqual(got["end"], src + len(timeline))
            self.assertEqual(got["state"], "ok" if len(timeline[:budget]) == len(timeline) else "late")
        self.assertEqual(count, 864)

    def test_rejects_bad_fields(self):
        for mutations in ({"start": -1}, {"source": 3}, {"seal": 0},
                          {"deadline": False}, {"wait": -1}, {"route": "other"},
                          {"foreign": 5}, {"id": ""}):
            with self.subTest(mutations=mutations):
                with self.assertRaises(ValueError):
                    assess(CARDS[0] | mutations)

    def test_duplicate_and_unchanged(self):
        cards = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(cards + [cards[0]])
        self.assertEqual(cards, CARDS)
        audit(cards)
        self.assertEqual(cards, CARDS)

    def test_missing_not_zero(self):
        row = CARDS[-1]
        self.assertEqual(assess(row)["state"], "unresolved")
        self.assertEqual(assess(row | {"start": 0})["state"], "ok")

    def test_irrelevant_order(self):
        self.assertEqual(audit(CARDS), audit(reversed(CARDS)))


if __name__ == "__main__":
    unittest.main()
