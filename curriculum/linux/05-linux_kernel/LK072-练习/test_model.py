import json
import unittest
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [("bound", 2), ("deferred", 1), ("failed", 1),
                    ("bound", 3), ("withdrawn", 1), ("bound", 1), ("deferred", 1)]
        for row, answer in zip(CARDS, expected, strict=True):
            out = assess(row)
            self.assertEqual((out["stage"], out["attempts"]), answer)

    def test_reference_by_coordinates(self):
        n = 0
        for steps, okay in product(permutations(("probe", "ready-main", "hint-main", "run")),
                                   (True, False)):
            t = steps.index
            if not okay:
                wanted, count = "failed", 1
            elif t("ready-main") < t("probe"):
                wanted, count = "bound", 1
            elif t("hint-main") < t("ready-main"):
                wanted, count = "deferred", 1
            elif t("run") < t("hint-main"):
                wanted, count = "queued", 1
            else:
                wanted, count = "bound", 2
            got = assess(dict(id="grid", config_ok=okay, events=list(steps)))
            self.assertEqual((got["stage"], got["attempts"]), (wanted, count))
            n += 1
        self.assertEqual(n, 48)

    def test_rollback_and_recheck(self):
        out = assess(CARDS[3])
        self.assertEqual(out["history"][0]["returned"], ["temporary"])
        self.assertEqual((out["history"][4]["stage"], out["history"][4]["held"]),
                         ("deferred", []))
        self.assertEqual(out["history"][4]["returned"], ["temporary"])
        self.assertEqual(out["held"], ["supplier", "temporary"])

    def test_coalesce_not_execution(self):
        out = assess(CARDS[0] | {"events": CARDS[0]["events"][:-1]})
        self.assertEqual((out["stage"], out["attempts"]), ("queued", 1))
        self.assertEqual(out["history"][-1]["outcome"], "coalesced")

    def test_malformed(self):
        for d in ({"events": ["physical"]}, {"events": None}, {"config_ok": 1},
                  {"id": ""}, {"extra": True}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(CARDS[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
