import itertools
import unittest
from model import classify, load, review


class SuiteTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        for index, patch in enumerate(d["modes"].values()):
            rows = {r["id"]: classify(patch.get(r["id"],r["input"]),d["capacity"]) for r in d["cases"]}
            self.assertEqual(sum(x != "ok" for x in rows.values()), 2)
            result, groups, bad, gap = review(d["cases"], rows)
            self.assertEqual((result,bad,gap), ("paper-pass",[],[]) if not index else ("reject",["stress-one"],[]))
            self.assertEqual(groups["pressure"], {"capacity":2} if not index else {"shape":1,"capacity":1})

    def test_independent_prefix_oracle(self):
        for cap, ops in itertools.product((1,2,3), itertools.product((-1,0,1,2,True), repeat=5)):
            alarm = "ok"
            for idx, value in enumerate(ops):
                if any(type(x) is not int or x not in [-1,0,1] for x in ops[:idx+1]):
                    alarm = "shape"
                elif ops[:idx+1].count(1) - ops[:idx+1].count(-1) < 0:
                    alarm = "order"
                elif ops[:idx+1].count(1) - ops[:idx+1].count(-1) > cap:
                    alarm = "capacity"
                if alarm != "ok":
                    break
            self.assertEqual(classify(ops, cap), alarm)

    def test_scope_and_missing(self):
        d = load()
        cases = d["cases"]
        good = {r["id"]:r["expected"] for r in cases}
        self.assertEqual(review(cases, dict(good, **{"stress-one":None}))[0], "hold")
        verdict, _, bad, gap = review(cases, dict(good, **{"stress-one":None,"stress-two":"shape"}))
        self.assertEqual((verdict,bad,gap), ("reject",["stress-two"],["stress-one"]))
        self.assertEqual(review(cases, dict(good, extra="ok"))[0], "bad-scope")
        self.assertEqual(review(cases+[cases[0]], good)[0], "bad-scope")
