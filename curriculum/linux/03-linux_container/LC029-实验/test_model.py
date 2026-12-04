from itertools import product
import unittest
from model import rows, variants

class ReplayTests(unittest.TestCase):
    def test_receipts(self):
        cases=list(rows())
        self.assertEqual(len(cases),10)
        for name,got,want in cases:
            with self.subTest(case=name):
                self.assertEqual(got,want)
                for end,_,ent,ex,*_ in got:
                    start=2 if name=="tail-drains-overshoot" else 1
                    self.assertEqual(end,start+ent-ex)
    def test_independent_two_event_grid(self):
        for n,cap in product(range(1,9),repeat=2):
            c=dict(start=list(range(n)),cap=cap,
                   events=[("x","exit",0),("a","enter",n)],before=[])
            # First exit creates capacity only when n is at or below cap.
            expected={(n-1+int(n<=cap),n,int(n<=cap),1,int(n>cap),0,0,cap),
                      (n-1+int(n<cap),n+int(n<cap),int(n<cap),1,int(n>=cap),0,0,cap)}
            self.assertEqual(set(variants(c)),expected)
            c["events"].reverse()
            self.assertEqual(set(variants(c)),expected)
    def test_schema_rejects_bad_bounded_input(self):
        for kwargs in (dict(cap=True),dict(start=["x","x"]),
                       dict(events=[("same","enter","x")]*2),
                       dict(events=[("a","policy",-1)])):
            with self.assertRaises(ValueError):
                variants({**dict(start=[], cap=1, events=[], before=[]),**kwargs})
