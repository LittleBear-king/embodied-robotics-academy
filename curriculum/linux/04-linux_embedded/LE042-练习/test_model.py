from fractions import Fraction
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import unittest

from model import assess, service, weighted, within

DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
BASE = DATA["base"]


def case(name):
    entry = next(x for x in DATA["cases"] if x["name"]==name)
    row = {**BASE,**entry.get("change",{})}
    row["flows"] = {k:{**v,**entry.get("flow_change",{}).get(k,{})} for k,v in row["flows"].items()}
    return assess(row)


class Budget(unittest.TestCase):
    def test_common_period_and_short_counterexample(self):
        out = case("average-pass-window-fail")
        hand = [Fraction(2*450+720,4000),Fraction(2*500+800,4000)]
        self.assertEqual(out["average"],dict(demand=list(map(str,hand)),status="pass"))
        self.assertEqual((out["window"]["work"],out["decision"]),(["1170","1300"],"reject"))
        self.assertEqual((out["flows"]["A"]["slots"],out["flows"]["B"]["slots"]),(45,72))

    def test_window_crossing_and_pass_is_only_demand(self):
        self.assertEqual(case("average-pass-window-cross")["decision"],"hold")
        self.assertEqual(case("capacity-check-pass")["decision"],"pass-demand")

    def test_unbounded_and_zero_weight(self):
        a = case("unbounded-extra-still-too-large")
        b = case("zero-count-ignores-irrelevant-upper")
        self.assertEqual((a["average"]["status"],a["window"]["work"],a["decision"]),
                         ("unknown",["1170",None],"reject"))
        self.assertEqual((b["average"]["status"],b["window"]["work"],b["window"]["status"]),
                         ("unknown",["450","500"],"pass"))

    def test_missing_scope_or_window(self):
        a,b = case("unrelated-evidence"), case("short-window-not-provided")
        self.assertEqual((a["decision"],a["average"],a["window"]),("hold",None,None))
        self.assertEqual((b["average"]["status"],b["window"],b["decision"]),("pass",None,"hold"))

    def test_malformed_and_exact_service(self):
        for change in ({"extra":[0,-1]},{"period":0},{"data":True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                service({**BASE["flows"]["A"],**change},100000)
        self.assertEqual(service(BASE["flows"]["A"],400000)[:2],(45,Fraction(225,2)))

    def test_independent_window_points(self):
        limits = {frozenset({True}):"pass",frozenset({False}):"fail",
                  frozenset({True,False}):"unknown"}
        pairs = list(combinations_with_replacement(range(3),2))
        worlds = 0
        for (a,b),(c,d),m,n,ceiling in product(pairs,pairs,range(3),range(3),range(4)):
            worlds += 1
            samples = [x*m+y*n for x,y in product(range(a,b+1),range(c,d+1))]
            ref = limits[frozenset(v<=ceiling for v in samples)]
            got = weighted([([a,b],m),([c,d],n)])
            self.assertEqual((got,within(got,ceiling)),([min(samples),max(samples)],ref))
        self.assertEqual(worlds,1296)


if __name__ == "__main__":
    unittest.main()
