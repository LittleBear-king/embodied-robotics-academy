import unittest
from rolling import *
class TestRolling(unittest.TestCase):
    def test_ground_truth(self):
        for row in T+(H,):
            s=feasible(row);self.assertLessEqual(s.lo,310000);self.assertGreaterEqual(s.hi,310000)
        self.assertEqual(validate(T,H),"相容")
    def test_sign_translation(self):
        for r in T:
            self.assertEqual(feasible(r),feasible(replace(r,start_um=r.end_um,end_um=r.start_um,ticks=-r.ticks)))
            self.assertEqual(feasible(r),feasible(replace(r,start_um=r.start_um+123456,end_um=r.end_um+123456)))
    def test_short_direction(self):
        for fail in (replace(H,ticks=0),replace(H,end_um=H.start_um),replace(H,ticks=-H.ticks),replace(H,count_bound=-1)):
            with self.assertRaises(ValueError):feasible(fail)
    def test_conflicts(self):
        f=replace(H,label="F",end_um=1930000)
        self.assertEqual(validate(T,f),"反证");self.assertIsNone(fit(T+(f,)))
    def test_domain_leak(self):
        self.assertEqual(validate(T,replace(H,condition="new")),"域外")
        with self.assertRaises(ValueError):validate(T,T[0])
        with self.assertRaises(ValueError):fit(T+(replace(H,condition="new"),))
        with self.assertRaises(ValueError):fit(T+(T[0],))
    def test_boundaries(self):
        self.assertEqual(Span(Q(1),Q(2)).intersect(Span(Q(2),Q(3))),Span(Q(2),Q(2)))
        self.assertLess(feasible(T[1]).hi-feasible(T[1]).lo,feasible(T[0]).hi-feasible(T[0]).lo)
if __name__=='__main__':unittest.main()
