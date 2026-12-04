from itertools import product
import unittest
from trace_model import Recorder, verify

def fixture(a=2,b=3,gap=1,stop=8,era='W',reverse=False):
    r=Recorder()
    args=(('W','lead',tuple('a'*a),0,2),(era,'body',tuple('b'*b),2+gap,stop))
    for row in args[::(-1 if reverse else 1)]:
        r.add(*row)
    return r.snapshot()

class TraceTests(unittest.TestCase):
    def test_independent_cartesian(self):
        n=0
        for a,b,gap,end,era,reverse in product(range(1,5),range(1,5),range(-1,5),range(7,10),('W','old'),(False,True)):
            observed=fixture(a,b,gap,end,era,reverse)
            known_ready=(a,b)==(2,3) and (2+gap in {3,4,5}) and end in {7,8}
            accept=era=='W' and not reverse and known_ready
            verdict,reasons=verify(observed,'W',8)
            self.assertEqual(verdict,'matches' if accept else 'mismatch')
            if accept:
                self.assertFalse(reasons)
            n+=1
        self.assertEqual(n,1152)

    def test_same_total_is_not_same_segments(self):
        self.assertEqual(verify(fixture(),'W',8),('matches',()))
        self.assertEqual(verify(fixture(a=3,b=2),'W',8),('mismatch',('segment-length',)))

    def test_missing_and_duplicate(self):
        normal=fixture()
        self.assertEqual(verify(normal[:1],'W',8),('partial',('event-count',)))
        self.assertEqual(verify(normal+(normal[1],),'W',8),('mismatch',('event-count',)))

    def test_snapshot_copy_and_invalid(self):
        a=['a','a']
        r=Recorder()
        r.add('W','lead',a,0,2)
        snap=r.snapshot()
        a[0]='b'
        self.assertEqual(snap[0].symbols,('a','a'))
        with self.assertRaises(ValueError):
            r.add('W','body',('b',),2,1)
