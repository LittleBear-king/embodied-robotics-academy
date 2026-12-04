import unittest
from dataclasses import replace
from replay import E,S,Audit,nominal

class Test(unittest.TestCase):
    def runlog(self,ev):
        a=Audit()
        for e in ev:a.add(e)
        return a
    def test_nominal_and_prefix(self):
        n=nominal()
        for i in range(len(n)): self.assertNotEqual(self.runlog(n[:i]).s,S.DONE)
        self.assertEqual(self.runlog(n).s,S.DONE)
    def test_correct_target_not_enough(self):
        n=nominal();a=self.runlog(n[:2]+[n[3]])
        self.assertEqual(a.s,S.REVIEW);self.assertEqual(a.records[-1].outcome,"expired")
    def test_deadline_edges(self):
        n=nominal()
        for t,s in [(70,S.LIFT),(71,S.REVIEW)]:
            self.assertEqual(self.runlog(n[:2]+[replace(n[2],ms=t)]).s,s)
    def test_duplicates_and_conflicts(self):
        n=nominal()
        a=self.runlog(n[:3]+[n[2],replace(n[2],source="planner")])
        self.assertEqual(a.records[-2].outcome,"duplicate");self.assertEqual(a.s,S.REVIEW)
    def test_isolation(self):
        n=nominal();a=self.runlog([replace(n[0],epoch="boot-old",ms=9999),replace(n[0],task="other")]+n)
        self.assertEqual(a.s,S.DONE)
    def test_source(self):
        n=nominal();a=self.runlog(n[:2]+[replace(n[2],source="scheduler")]);self.assertEqual(a.s,S.GRIP)
    def test_order_and_equal_times(self):
        n=nominal();a=self.runlog([n[0],replace(n[1],ms=0)]);self.assertEqual(a.s,S.GRIP)
        a=self.runlog(n[:2]+[replace(n[2],ms=29)]);self.assertEqual(a.s,S.REVIEW)
    def test_cancel_and_terminal(self):
        n=nominal();c=replace(n[2],seq=100,event="cancel",source="operator")
        a=self.runlog(n[:2]+[c]+n[2:]);self.assertEqual(a.s,S.REVIEW)
        a=self.runlog([n[0],c]+n[1:]);self.assertEqual(a.s,S.ABORT)
        a=self.runlog(n+[replace(c,ms=250)]);self.assertEqual(a.s,S.DONE)
    def test_invalid_no_clock_move(self):
        n=nominal();a=self.runlog([replace(n[0],seq=-1),replace(n[0],ms=True)]+n);self.assertEqual(a.s,S.DONE)
    def test_time_shift(self):
        n=nominal(); a=self.runlog([replace(e,ms=e.ms+137) for e in n]);self.assertEqual(a.s,S.DONE)
if __name__=='__main__':unittest.main(verbosity=2)
