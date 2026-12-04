import json
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
ITEMS = list("abc")


def possibilities(row):
    legal = []
    logs = set(row["logged"])
    for world in product(("done", "drop", "pending"), repeat=len(row["planned"])):
        sets = {key: {i for i, v in zip(row["planned"], world, strict=True) if v == key}
                for key in ("done", "drop", "pending")}
        if not logs <= sets["done"]:
            continue
        if any(not set(row["proved_" + k]) <= sets[k] for k in sets):
            continue
        if row["record_complete"] and logs != sets["done"]:
            continue
        legal.append(dict({k: len(v) for k, v in sets.items()},
                          missing_done_log=len(sets["done"] - logs)))
    return legal


class Cases(unittest.TestCase):
    def test_fixed_cards(self):
        result = audit(CARDS)
        a, b, c, d, e, f = (result[r["name"]] for r in CARDS)
        self.assertEqual((a["done"], a["drop"], a["missing_done_log"]),
                         ([3, 3], [1, 1], [1, 1]))
        self.assertEqual((b["done"], b["drop"], b["pending"], b["missing_done_log"]),
                         ([2, 4], [0, 2], [0, 2], [0, 2]))
        self.assertEqual(b | {"sample_full": False}, c)
        self.assertEqual((d["done"], d["pending"]), ([2, 2], [0, 1]))
        self.assertEqual(e["pending"], [2, 2])
        self.assertEqual((f["done"], f["sample_full"]), ([0, 2], None))

    def test_432_evidence_sets(self):
        count = 0
        for evidence, coverage in product(
                product(("none", "log", "done", "drop", "pending", "both"), repeat=3),
                (False, True)):
            row = dict(name="grid", planned=ITEMS[:], logged=[], proved_done=[],
                       proved_drop=[], proved_pending=[], record_complete=coverage,
                       peak=1, capacity=1)
            for item, e in zip(ITEMS, evidence, strict=True):
                if e in ("log", "both"):
                    row["logged"].append(item)
                if e in ("done", "both"):
                    row["proved_done"].append(item)
                if e in ("drop", "pending"):
                    row["proved_" + e].append(item)
            worlds = possibilities(row)
            if not worlds:
                with self.assertRaises(ValueError):
                    assess(row)
            else:
                got = assess(row)
                for key in worlds[0]:
                    values = [w[key] for w in worlds]
                    self.assertEqual(got[key], [min(values), max(values)])
            count += 1
        self.assertEqual(count, 432)

    def test_conflicts(self):
        for delta in ({"proved_pending": ["a"]}, {"logged": ["cedar"]},
                      {"planned": ["a", "a"]}, {"peak": 3},
                      {"record_complete": True}, {"capacity": False}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                assess(CARDS[0] | delta)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)

    def test_bounds_not_joint(self):
        worlds = possibilities(CARDS[1])
        self.assertTrue(any(w["done"] == 4 for w in worlds))
        self.assertTrue(any(w["drop"] == 2 for w in worlds))
        self.assertFalse(any(w["done"] == 4 and w["drop"] == 2 for w in worlds))

    def test_late_snapshot_not_assumed(self):
        row = CARDS[-1] | {"peak": 0}
        self.assertEqual(assess(CARDS[-1]) | {"sample_full": False}, assess(row))


if __name__ == "__main__":
    unittest.main()
