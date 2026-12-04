from itertools import product
from fractions import Fraction as F
import json
import unittest
from model import assess, report, FIXTURE
BASE = json.loads(FIXTURE.read_text())["base"]

class PwmTests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(report()["base"],("nominal",15,6,F(2,5),F(2,5),F(3,70)))
        self.assertEqual(report()["reverse"][4],F(3,5))
    def test_lexicographic_oracle(self):
        counts = 0
        for period in range(1,23):
            for halfwidth in range(2*period+1):
                counts += 1
                w = F(halfwidth,2)
                # All periods admit all three classes, so the period can be
                # selected before considering any width.
                p = next(p for d in range(24) for p in (6,9,12,15,18) if abs(p-period)==d)
                if w==0:
                    wanted=0
                elif w==period:
                    wanted=p
                else:
                    wanted=next(x for e in range(50) for x in range(3,p,3)
                                if abs(2*x-halfwidth)==e)
                self.assertEqual(assess(BASE | dict(period=period,width=w))[1:3],(p,wanted))
        self.assertEqual(counts,528)
    def test_disabled_table(self):
        truth = {(False,"low"):True,(True,"low"):False,
                 (False,"high"):False,(True,"high"):True}
        for rev, level in product((True,False),("low","high","high_z",None)):
            self.assertEqual(assess(BASE|dict(reverse=rev,enabled=False,stopped=level)),
                             ("disabled",level,truth.get((rev,level))))
    def test_endpoints(self):
        rr=report()
        self.assertEqual(rr["zero"][1:5],(15,0,0,0))
        self.assertEqual(rr["full"][1:5],(15,15,1,1))
        self.assertEqual(rr["unsupported_zero"],("reject",))
        self.assertEqual(rr["unknown_zero"],("unknown",))
    def test_invalid(self):
        self.assertEqual(report()["invalid"],("reject",))
        self.assertEqual(assess(BASE|dict(period=0,width=0,enabled=False)),("reject",))
    def test_half_tick_tie(self):
        self.assertEqual(report()["tie"][1:3],(12,3))
