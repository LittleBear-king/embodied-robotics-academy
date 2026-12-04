from itertools import permutations, product
import json
from pathlib import Path
import unittest

from model import classify

PACK = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
TARGET = PACK["target"]
ROWS = {c["name"]:c["rows"] for c in PACK["cases"]}


class Trace(unittest.TestCase):
    def test_recover_in_two_orders(self):
        for name in ("late-recovery","recover-start-before-ready"):
            out = classify(TARGET,ROWS[name])
            self.assertEqual((out["phase"],out["attempts"]),("bound",2))

    def test_ready_does_not_repair_terminal_error(self):
        first = classify(TARGET,ROWS["fixed-failure-then-supplier-ready"])
        later = classify(TARGET,ROWS["defer-then-fixed-failure"])
        self.assertEqual((first["phase"],first["ready"],first["attempts"]),("fixed-failure",True,1))
        self.assertEqual((later["phase"],later["ready"],later["attempts"]),("fixed-failure",True,2))

    def test_evidence_cutoffs_and_wrong_scope(self):
        expected = {"ready-no-retry-seen":("ready-no-retry", True, 0),
                    "retry-result-missing":("in-probe", False, 1),
                    "another-dependency":("pending-other", True, 0),
                    "same-generation-foreign-supplier":("pending-supplier", False, 1),
                    "no-probe-seen":("no-start", True, 0)}
        for name, want in expected.items():
            s = classify(TARGET,ROWS[name])
            self.assertEqual((s["phase"],s["ready"],s["ignored"]),want)

    def test_bad_pairing_or_shape(self):
        bad = classify(TARGET,ROWS["old-attempt-result"])
        self.assertEqual((bad["status"],bad["at"],bad["active"]),("invalid-trace",5,2))
        for events in ([[1,"gA","clock-card","ready",1]],
                       [[1,"gA","preview","start",1],[1,"gA","preview","fatal",1]]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                classify(TARGET,events)

    def test_same_supplier_reason_is_not_second_missing_dependency(self):
        cards = [(1,"gA","preview","start",1),(2,"gA","clock-card","ready",None),
                 (3,"gA","preview","defer-supplier",1)]
        self.assertEqual(classify(TARGET,cards)["status"],"invalid-trace")
        cards[-1] = (3,"gA","preview","defer-other",1)
        self.assertEqual(classify(TARGET,cards)["phase"],"pending-other")

    def test_independent_position_grid(self):
        outcomes = ("defer-supplier","defer-other","ok","fatal")
        total = valid = 0
        for out1, out2 in product(outcomes,repeat=2):
            tokens = {"S":("preview","start",1), "E":("preview",out1,1),
                      "T":("preview","start",2), "G":("preview",out2,2),
                      "R":("clock-card","ready",None)}
            for order in permutations("SETGR"):
                pos = dict(zip(order,range(5)))
                eligible = pos["S"] < pos["E"] < pos["T"] < pos["G"] and out1.startswith("defer-")
                for key, mark in (("E",out1),("G",out2)):
                    if mark == "defer-supplier":
                        eligible = eligible and pos[key] < pos["R"]
                    elif mark == "ok":
                        eligible = eligible and pos["R"] < pos[key]
                events = [(i,"gA",*tokens[k]) for i,k in enumerate(order,1)]
                got = classify(TARGET,events)["status"] == "observed"
                self.assertEqual(got,eligible)
                total += 1
                valid += got
        self.assertEqual((total,valid),(1920,24))


if __name__ == "__main__":
    unittest.main()
