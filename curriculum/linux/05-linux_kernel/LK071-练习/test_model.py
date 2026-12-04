import json
import unittest
from copy import deepcopy
from itertools import combinations, permutations, product
from pathlib import Path

from model import assess, audit


CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Cases(unittest.TestCase):
    def test_fixed(self):
        expected = [("available", []), ("bound", ["buffer", "clock"]), ("available", []),
                    ("bound", ["buffer", "clock"]), ("withdrawn", []), ("withdrawn", [])]
        for card, want in zip(CASES, expected, strict=True):
            got = assess(card)
            self.assertEqual((got["stage"], got["held"]), want)
        self.assertEqual(assess(CASES[2])["history"][-1]["outcome"], "rolled_back")
        self.assertEqual(assess(CASES[4])["history"][4]["outcome"], "wrong_stage")

    def test_slot_reference_grid(self):
        n = 0
        resources = ["clock", "buffer"]
        busy_sets = [list(s) for k in range(3) for s in combinations(resources, k)]
        for steps, busy, same_bus, same_key in product(
                permutations(("propose", "clock", "buffer", "finish")), busy_sets,
                (False, True), (False, True)):
            row = CASES[1] | dict(steps=list(steps), busy=busy, driver=[
                "paper-a" if same_bus else "paper-b", "panel" if same_key else "other", "M1"])
            result = assess(row)
            t = steps.index
            possible_probe = same_bus and same_key and t("propose") < t("finish")
            expected = possible_probe and all(
                t("propose") < t(k) < t("finish") and k not in busy for k in resources)
            self.assertEqual(result["stage"] == "bound", expected)
            if possible_probe and not expected:
                self.assertEqual(result["history"][t("finish")]["held"], [])
            self.assertEqual(result["externally_busy"], sorted(busy))
            n += 1
        self.assertEqual(n, 384)

    def test_rollback_does_not_revoke_foreign(self):
        got = assess(CASES[2])
        self.assertEqual(got["history"][1]["held"], ["clock"])
        self.assertEqual(got["history"][3]["held"], [])
        self.assertEqual(got["externally_busy"], ["buffer"])

    def test_candidate_not_bound(self):
        got = assess(CASES[1] | {"steps": ["propose", "clock", "buffer"]})
        self.assertTrue(got["basic_match"])
        self.assertEqual(got["stage"], "probing")

    def test_malformed(self):
        for d in ({"steps": ["reboot"]}, {"busy": ["clock", "clock"]}, {"need": []},
                  {"device": ["paper-a", None, "D"]}, {"id": ""}, {"extra": True}):
            with self.subTest(d=d), self.assertRaises(ValueError):
                assess(CASES[0] | d)

    def test_duplicate_and_no_mutation(self):
        rows = deepcopy(CASES)
        with self.assertRaises(ValueError):
            audit(rows + [rows[0]])
        self.assertEqual(audit(rows), audit(reversed(rows)))
        self.assertEqual(rows, CASES)


if __name__ == "__main__":
    unittest.main()
