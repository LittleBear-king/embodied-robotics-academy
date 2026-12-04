from collections import Counter
from itertools import combinations_with_replacement, product
from pathlib import Path
import json
import unittest

from model import assess, difference, outcome

PACKET = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
BASE = PACKET["baseline"]
CASES = {c["name"]: {**BASE, **c["changes"]} for c in PACKET["cases"]}


class Capstone(unittest.TestCase):
    def test_reference_and_main_fault(self):
        self.assertEqual(assess(CASES["clean"])["decision"], "accept")
        fault = assess(CASES["fault"])
        self.assertEqual(fault["decision"], "reject")
        gates = fault["gates"]
        self.assertEqual({k for k, v in gates.items() if v["status"] == "fail"}, {"boot", "undo"})
        self.assertEqual(gates["memory"]["diff"], [0, 3])
        self.assertEqual(gates["schedule"]["diff"], [1, 4])
        self.assertEqual(gates["life"]["status"], "unknown")
        self.assertEqual(gates["replay"]["status"], "pass")

    def test_identity_invalidation(self):
        for name, row, decision in [
            ("wrong", CASES["wrong-artifact"], "reject"),
            ("missing", {**BASE, "identity": None}, "hold")
        ]:
            with self.subTest(name=name):
                got = assess(row)
                self.assertEqual(got["decision"], decision)
                self.assertEqual(sum(x["reason"] == "unbound-to-candidate" for x in got["gates"].values()), 7)

    def test_ambiguity_scope_and_replay_are_distinct(self):
        a = assess(CASES["ambiguous-boot"])
        self.assertEqual((a["decision"], a["gates"]["boot"]["status"]), ("hold", "unknown"))
        b = assess(CASES["wrong-scope"])
        self.assertEqual((b["decision"], b["gates"]["schedule"]["diff"]), ("hold", None))
        c = assess(CASES["same-but-wrong"])
        self.assertEqual((c["decision"], c["gates"]["replay"]["status"]), ("reject", "fail"))

    def test_malformed_not_silent(self):
        for row in ({**BASE, "boot": [12, 10]}, {**BASE, "life": [True, True, 1]},
                    {**BASE, "undo": [True, True, "untracked"]}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                assess(row)

    def test_independent_integer_difference(self):
        bounds = [list(x) for x in combinations_with_replacement(range(5), 2)]
        count = 0
        for b, c, cap in product(bounds, bounds, range(-2, 4)):
            deltas = [y - x for x in range(b[0], b[1] + 1) for y in range(c[0], c[1] + 1)]
            truths = {d <= cap for d in deltas}
            state = {frozenset({True}): "pass", frozenset({False}): "fail",
                     frozenset({True, False}): "unknown"}[frozenset(truths)]
            self.assertEqual(difference(b, c, cap), (state, [min(deltas), max(deltas)]))
            count += 1
        self.assertEqual(count, 1350)

    def test_independent_gate_matrix(self):
        total = Counter()
        for scenario in product(("pass", "fail", "unknown"), repeat=8):
            fail = {i for i, status in enumerate(scenario) if status == "fail"}
            untested = {i for i, status in enumerate(scenario) if status == "unknown"}
            ref = "reject" if fail else "hold" if untested else "accept"
            got = outcome(scenario)
            self.assertEqual(got, ref)
            total[got] += 1
        self.assertEqual(total, dict(accept=1, hold=255, reject=6305))


if __name__ == "__main__":
    unittest.main()
