from itertools import product
import json
from pathlib import Path
import unittest

from model import assess

DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
BASE = DATA["base"]
CASES = {c["name"]: {**BASE, **c["change"]} for c in DATA["cases"]}
FACTS = ("archive", "loader", "admit", "board", "medium", "target")


def first_root_reference(row):
    before_root = {"builtin"}
    if row["archive"] and row["loader"] and row["admit"]:
        before_root.add("early")
    independently_readable_fw = row["firmware"] == "embedded" or (
        row["archive"] and row["firmware"] == "early")
    return (all(row[k] for k in ("board", "medium", "target")) and independently_readable_fw
            and row["host"] in before_root and row["fs"] in before_root)


class Boot(unittest.TestCase):
    def test_rounds_and_direct_firmware(self):
        for name, when in (("direct", 3), ("early-driver", 5), ("early-firmware-no-loader", 4)):
            with self.subTest(case=name):
                out = assess(CASES[name])
                self.assertEqual((out["result"], out["confirmed"]["round"]["R"]), ("reachable", when))
        self.assertNotIn("L", assess(CASES["early-firmware-no-loader"])["confirmed"]["round"])

    def test_three_cycles_are_separate(self):
        for name, node in (("driver-behind-root", "Hc"), ("filesystem-behind-root", "Fc"),
                           ("builtin-firmware-behind-root", "W")):
            with self.subTest(case=name):
                out = assess(CASES[name])
                self.assertEqual(out["result"], "blocked")
                self.assertIn("R", out["optimistic"]["missing"][node])
                self.assertNotIn("R", out["optimistic"]["round"])

    def test_missing_rejected_and_irrelevant(self):
        self.assertEqual(assess(CASES["unknown-loader"])["result"], "unproven")
        self.assertEqual(assess(CASES["rejected-module"])["result"], "blocked")
        self.assertEqual(assess(CASES["unknown-not-needed"])["result"], "reachable")

    def test_bad_inputs(self):
        for change in ({"loader": 1}, {"host": "maybe"}, {"firmware": "builtin"}, {"extra": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess({**BASE, **change})

    def test_independent_complete_worlds(self):
        worlds = 0
        for host, fs, firmware, inputs in product(
                ("builtin", "early", "root", "none"), ("builtin", "early", "root", "none"),
                ("embedded", "early", "root", "none"), product((False, True), repeat=6)):
            row = dict(host=host, fs=fs, firmware=firmware, **dict(zip(FACTS, inputs)))
            desired = "reachable" if first_root_reference(row) else "blocked"
            self.assertEqual(assess(row)["result"], desired)
            worlds += 1
        self.assertEqual(worlds, 4096)

    def test_all_completions_of_partial_facts(self):
        worlds = 0
        for inputs in product((False, True, None), repeat=6):
            row = dict(host="early", fs="builtin", firmware="early", **dict(zip(FACTS, inputs)))
            unset = [k for k in FACTS if row[k] is None]
            observed = {first_root_reference({**row, **dict(zip(unset, fill))})
                        for fill in product((False, True), repeat=len(unset))}
            desired = ("reachable" if observed == {True} else
                       "blocked" if observed == {False} else "unproven")
            self.assertEqual(assess(row)["result"], desired)
            worlds += 1
        self.assertEqual(worlds, 729)


if __name__ == "__main__":
    unittest.main()
