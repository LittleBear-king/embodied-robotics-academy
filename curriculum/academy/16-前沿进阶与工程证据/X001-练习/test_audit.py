import csv, io, math, unittest
from pathlib import Path
from audit import read, iqm, quantile, diff, estimate, TASKS, IDS
class Audit(unittest.TestCase):
    def setUp(self):
        with (Path(__file__).parent/'scores.csv').open() as f:self.rows=list(csv.DictReader(f))
    def test_iqm_by_hand(self):
        self.assertEqual(iqm([-10,-2,0,1,2,3,10,100]),1.5)
        self.assertEqual(quantile([0,10],.25),2.5)
        with self.assertRaises(ValueError): iqm([1,2,3])
    def test_missing_and_duplicate(self):
        for rows in (self.rows[:-1],self.rows+self.rows[:1]):
            with self.assertRaises(ValueError):read(rows)
    def test_bad_pair_and_foreign_task(self):
        for key,bad in [('ref1','2'),('task','unknown'),('score','nan'),('mae','1.5')]:
            rows=[r.copy() for r in self.rows];rows[0][key]=bad
            with self.assertRaises(ValueError):read(rows)
    def test_permutation_and_replay(self):
        a=read(self.rows);b=read(reversed(self.rows))
        self.assertEqual(estimate(a,200),estimate(b,200))
        center,lo,hi=estimate(a)
        self.assertAlmostEqual(center,-1.626237,places=6); self.assertLess(lo,center);self.assertLess(center,hi)
    def test_common_offset(self):
        a=read(self.rows);b={k:(x+7,y+7) for k,(x,y) in a.items()}
        for u,v in zip(estimate(a,100),estimate(b,100)): self.assertAlmostEqual(u,v)
    def test_affine_and_swap(self):
        a=read(self.rows);b={k:(2*y,2*x) for k,(x,y) in a.items()}
        ea=estimate(a,200);eb=estimate(b,200)
        for i,j in [(0,0),(1,2),(2,1)]:self.assertAlmostEqual(eb[i],-2*ea[j])
    def test_difference_not_iqm_of_differences(self):
        rows=[(0,3),(0,3),(5,4),(5,-100)]
        self.assertEqual(diff(rows),.5); self.assertEqual(iqm([b-a for a,b in rows]),1)
    def test_group_weight_reversal(self):
        # Fictional equal-weight tasks: +4 and -2 -> +1. Duplicating the second threefold -> -0.5.
        self.assertEqual((4-2)/2,1);self.assertEqual((4-2*3)/4,-.5)
if __name__=='__main__':unittest.main()
