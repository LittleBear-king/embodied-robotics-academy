from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import unittest

from model import check, ideal

DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
PLAN = DATA["plan"]
FIXTURES = {c["name"]:c for c in DATA["cases"]}


def case(name):
    row = FIXTURES[name]
    return check({**PLAN,**row.get("overrides",{})},row["trace"])


class Sketch(unittest.TestCase):
    def test_combined_vs_split(self):
        c,s,b = (case(n) for n in ("combined","split-permitted","split-rejected"))
        self.assertEqual((c["status"],c["route"],c["validated_slots"]),("accepted","combined",45))
        self.assertEqual((s["status"],s["route"],s["validated_slots"]),("accepted","split",45))
        self.assertEqual((b["status"],b["reason"]),("invalid","split-not-allowed"))

    def test_nack_owner_and_direction(self):
        a,b,c = (case(n) for n in ("target-nack","wrong-tail-owner","wrong-direction"))
        self.assertEqual((a["status"],a["at"],a["validated_slots"]),("rejected",3,9))
        self.assertEqual((b["status"],b["reason"]),("invalid","expected-CA"))
        self.assertEqual((c["status"],c["reason"]),("invalid","expected-AW"))

    def test_prefix_and_early_end(self):
        a,b,c = (case(n) for n in ("prefix-only","early-read-stop","index-order"))
        self.assertEqual((a["status"],a["validated_slots"]),("prefix",35))
        self.assertEqual((b["status"],b["reason"]),("invalid","expected-CA"))
        self.assertEqual((c["status"],c["reason"]),("invalid","expected-W"))

    def test_malformed(self):
        for plan, trace in (({**PLAN,"address":128},[]),(PLAN,[["TA",1]]),(PLAN,[["S",5]])):
            with self.subTest(plan=plan, trace=trace), self.assertRaises(ValueError):
                check(plan,trace)

    def test_independent_mutation_grid(self):
        count = successes = 0
        for split, allow, wrong, nack, bad_tail, short in product((False,True), repeat=6):
            a = [["S",None],["AW",97 if wrong else 96],["TA",not nack],["W",23],["TA",True]]
            middle = [["P",None],["S",None]] if split else [["SR",None]]
            tail = [["R",77]] if short else [["R",77],["CA",True],["R",81]]
            trace = a + middle + [["AR",97],["TA",True]] + tail + [["CA",bad_tail],["P",None]]
            expected = not (wrong or nack or bad_tail or short or (split and not allow))
            got = check({**PLAN,"allow_split":allow},trace)["status"] == "accepted"
            self.assertEqual(got,expected)
            count += 1
            successes += got
        self.assertEqual((count,successes),(64,3))

    def test_independent_slot_walk(self):
        worlds = 0
        for k,n,hz in product(range(1,4),range(1,9),(100000,400000)):
            segments = [("address-write",), ("selection",)*k, ("address-read",), ("data",)*n]
            pulses = [(label, pos) for segment in segments for label in segment for pos in range(9)]
            count = len(pulses)
            self.assertEqual(ideal(k,n,hz),(count,sum((Fraction(1000000,hz) for _ in pulses),Fraction())))
            worlds += 1
        self.assertEqual(worlds,48)


if __name__ == "__main__":
    unittest.main()
