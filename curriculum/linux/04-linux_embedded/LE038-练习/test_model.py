from fractions import Fraction
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import unittest

from model import assess, clock_range, timing

PACK = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
CASES = {item["name"]:{**PACK["base"],**item["changes"]} for item in PACK["cases"]}
STATES = {frozenset({True}):"pass", frozenset({False}):"fail", frozenset({True,False}):"unknown"}


class Budget(unittest.TestCase):
    def test_deadline_three_cases(self):
        for name, decision, gap in (("deadline-edge","accept",[-2,0]),
                                    ("deadline-crossing","hold",[-1,1]),("late","reject",[1,3])):
            with self.subTest(name=name):
                a = assess(CASES[name])
                self.assertEqual((a["decision"],a["power"],a["joint"],a["gap"]),
                                 (decision,[6,9],[7,9],gap))

    def test_non_interchangeable_gates(self):
        out = assess(CASES["rate-out"])
        self.assertEqual((out["decision"], out["gates"]["time"],out["child"]),
                         ("reject","pass",["30","32"]))
        out = assess(CASES["voltage-crossing"])
        self.assertEqual((out["decision"],out["gates"]["voltage"]),("hold","unknown"))
        out = assess(CASES["fraction-edge"])
        self.assertEqual((out["decision"],out["child"]),("hold",["49/2","51/2"]))

    def test_missing_and_unbound(self):
        a,b = (assess(CASES[n]) for n in ("missing-clock","not-bound"))
        self.assertEqual((a["joint"],a["gates"]["voltage"],a["gates"]["clock"]), (None,"pass","pass"))
        self.assertEqual((b["joint"],b["child"],set(b["gates"].values())), (None,None,{"unknown"}))

    def test_malformed(self):
        for change in ({"divisor":0},{"enable":[3,2]},{"deadline":True},{"parent":["48",52]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess({**PACK["base"],**change})

    def test_independent_time_worlds(self):
        bounds = [list(r) for r in combinations_with_replacement(range(3),2)]
        count = 0
        for e,s,c,limit in product(bounds,bounds,bounds,range(4)):
            durations = list(product(*(range(r[0],r[1]+1) for r in (e,s,c))))
            powers = [x+y for x,y,_ in durations]
            joins = [x+y if x+y>z else z for x,y,z in durations]
            truth = frozenset(t<=limit for t in joins)
            self.assertEqual(timing(e,s,c,limit),
                             (STATES[truth],[min(powers),max(powers)],[min(joins),max(joins)],
                              [min(joins)-limit,max(joins)-limit]))
            count += 1
        self.assertEqual(count,864)

    def test_independent_rational_range(self):
        bounds = [list(r) for r in combinations_with_replacement(range(1,4),2)]
        count = 0
        for parent, allowed, divisor in product(bounds,bounds,range(1,4)):
            values = [Fraction(i,3*divisor) for i in range(3*parent[0],3*parent[1]+1)]
            truth = frozenset(allowed[0]<=v<=allowed[1] for v in values)
            self.assertEqual(clock_range(parent,divisor,allowed), (STATES[truth],[min(values),max(values)]))
            count += 1
        self.assertEqual(count,108)


if __name__ == "__main__":
    unittest.main()
