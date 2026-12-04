import json
import unittest
from copy import deepcopy
from itertools import combinations, permutations
from pathlib import Path

from model import assess, audit


CARDS = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed_counterexamples(self):
        expected = [None, "missed_progress", None, "uncertified_output", None,
                    "retired_with_claim", None, None]
        for row, issue in zip(CARDS, expected, strict=True):
            self.assertEqual(assess(row)["issue"], issue)
        self.assertEqual(assess(CARDS[3])["public"], [0, 1])
        self.assertEqual(assess(CARDS[4])["history"][2], "not_retired")
        self.assertEqual(assess(CARDS[6])["history"][0], "no_live_claim")

    def test_handoff_reference_by_positions(self):
        n = 0
        bad = 0
        for order in permutations(("check", "arm", "publish", "hint")):
            t = order.index
            if not (t("check") < t("arm") and t("publish") < t("hint")):
                continue
            for policy in ("guarded", "unchecked"):
                row = dict(id="test", phase="handoff", policy=policy, steps=[*order, "run"])
                got = assess(row)
                good = t("arm") < t("hint") or policy == "guarded"
                self.assertEqual(got["completed"], good)
                self.assertEqual(got["issue"], None if good else "missed_progress")
                n += 1
                bad += not good
        self.assertEqual((n, bad), (12, 3))

    def test_snapshot_reference_by_nonoverlap(self):
        n = 0
        for selected in combinations(range(8), 4):
            w = iter(("WB", "WX", "WY", "WE"))
            r = iter(("RS", "RX", "RY", "RE"))
            steps = [next(w) if j in selected else next(r) for j in range(8)]
            t = steps.index
            separation = t("WE") < t("RS") or t("RE") < t("WB")
            values = [int(t("WX") < t("RX")), int(t("WY") < t("RY"))]
            for policy in ("guarded", "unchecked"):
                got = assess(dict(id="snap", phase="snapshot", policy=policy, steps=steps))
                self.assertEqual(got["certificate"], separation)
                self.assertEqual(got["public"], values if separation or policy == "unchecked" else None)
                n += 1
        self.assertEqual(n, 140)

    def test_lifetime_reference_by_intervals(self):
        n = 0
        for steps in permutations(("hold", "use", "return", "close", "retire")):
            t = steps.index
            if not (t("hold") < t("use") < t("return") and t("close") < t("retire")):
                continue
            live_at_retire = t("hold") < t("close") < t("retire") < t("return")
            for p in ("guarded", "unchecked"):
                got = assess(dict(id="life", phase="lifetime", policy=p, steps=list(steps)))
                self.assertEqual(got["issue"], "retired_with_claim" if live_at_retire and
                                 p == "unchecked" else None)
                self.assertEqual(got["retired"], not live_at_retire or p == "unchecked")
                n += 1
        self.assertEqual(n, 20)

    def test_malformed(self):
        for change in ({"phase": "real"}, {"policy": "external"}, {"steps": ["run", "run"]},
                       {"steps": [7]}, {"id": ""}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess(CARDS[0] | change)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CARDS)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CARDS)


if __name__ == "__main__":
    unittest.main()
