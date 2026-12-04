import itertools
import unittest
from dataclasses import replace
from fractions import Fraction as F
from release import Sample, baseline, assess, tally

class TestRelease(unittest.TestCase):
    def test_independent_gate_matrix(self):
        mixed = 0
        columns = ('shape','adc','period','sync','cover')
        streams = (
            (("x","x"),("x","y"),None),
            (7,8,None),
            ((14,2,1,15),(14,2,1,2),(14,2,1,20)),
            ((5,5),(8,9),(5,8)),
            (True,False,None),
        )
        for states in itertools.product(range(3),repeat=5):
            values=[series[state] for series,state in zip(streams,states)]
            item=Sample(*values, 12)
            verdict, reasons, payload=assess(item)
            expected=('reject' if 1 in states else 'unknown' if 2 in states else 'accept')
            self.assertEqual(verdict,expected)
            self.assertEqual(set(reasons),{name for name,s in zip(columns,states) if s})
            self.assertEqual(payload,(F(15,2),4,(0,0)) if expected=='accept' else None)
            mixed+=1
        self.assertEqual(mixed,243)
        fixtures = (Sample(*(series[state] for series,state in zip(streams,states)), 12)
                    for states in itertools.product(range(3),repeat=5))
        self.assertEqual(tally(fixtures),(243,1,211,31))

    def test_publish_independence(self):
        s=baseline()
        for receipt in (-100,0,1000,None):
            self.assertEqual(assess(s),assess(replace(s,receipt=receipt)))

    def test_boundaries(self):
        s=baseline()
        self.assertEqual(assess(replace(s,raw=0))[2][0],F(1,2))
        self.assertEqual(assess(replace(s,sync=(4,6)))[0],'accept')
        self.assertEqual(assess(replace(s,sync=(4,7)))[0],'unknown')
        self.assertEqual(assess(replace(s,period=(7,7,1,16)))[2][1],16)
        self.assertEqual(assess(replace(s,period=(7,7,0,0)))[0],'unknown')

    def test_reconciliation(self):
        items=(baseline(),replace(baseline(),coverage=None),
               replace(baseline(),raw=8,coverage=None))
        self.assertEqual(tally(items), (3,1,1,1))
        self.assertEqual(tally(()), (0,0,0,0))
