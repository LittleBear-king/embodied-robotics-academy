import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        wanted = [("parked", True, "not_ready"), ("done", False, "consumed"),
                  ("done", False, "consumed"), ("parked", False, "condition_false"),
                  ("parked", True, "not_ready"), ("done", False, "not_ready"),
                  ("done", False, "consumed")]
        for row, expect in zip(CARDS, wanted, strict=True):
            result = assess(row)
            self.assertEqual((result["stage"], result["item"], result["trace"][-1]["outcome"]), expect)

    def test_coordinate_reference(self):
        checked = 0
        events = ("probe", "register", "publish", "notify", "other_take")
        for seq, policy in product(permutations(events), ("guarded", "unchecked")):
            t = seq.index
            registered = t("register")
            publish = t("publish")
            notification = t("notify")
            steal = t("other_take")
            item_on_register = publish < registered and not publish < steal < registered
            can_run = registered < notification or policy == "guarded" and item_on_register
            item_on_dispatch = steal < publish
            result = assess(dict(id="grid", policy=policy, steps=list(seq) + ["dispatch"]))
            expected = ("not_ready" if not can_run else
                        "consumed" if item_on_dispatch else "condition_false")
            self.assertEqual(result["trace"][-1]["outcome"], expected)
            self.assertEqual(result["item"], item_on_dispatch and not can_run)
            checked += 1
        self.assertEqual(checked, 240)

    def test_notify_never_creates_item(self):
        h = assess(CARDS[2])["trace"]
        self.assertEqual((h[1]["stage"], h[1]["item"]), ("ready", False))
        self.assertEqual(h[2]["outcome"], "condition_false")

    def test_repeated_hints_not_items(self):
        h = assess(CARDS[5])["trace"]
        self.assertEqual(h[3]["outcome"], "already_ready")
        self.assertEqual(sum(e["outcome"] == "consumed" for e in h), 1)

    def test_malformed(self):
        for delta in ({"steps": ["sleep"]}, {"steps": None}, {"id": ""},
                      {"policy": "device"}, {"extra": False}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                assess(CARDS[0] | delta)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
