import unittest
from dataclasses import replace
from replay import cases,outcome,PASS as P,FAIL as F,UNKNOWN as U,BASELINE,edit
class TestReplay(unittest.TestCase):
    def test_table(self):
        answers=[(P,P,P),(P,P,F),(P,F,P),(P,P,F),(P,P,U),(P,P,U),(P,U,P),(U,U,U),(P,P,P),(P,P,F),(F,P,P),(U,U,U)]
        for (k,v),exp in zip(cases().items(),answers,strict=True):
            with self.subTest(k=k): self.assertEqual(tuple(outcome(v).values()),exp)
    def test_translation_invariance(self):
        for rows in cases().values():
            self.assertEqual(outcome(rows),outcome(tuple(replace(r,x=r.x+11,y=r.y-3) for r in rows)))
    def test_gray_edges(self):
        for d,want in ((.004,P),(.0041,U),(.008,U),(.0081,F)):
            self.assertEqual(outcome(edit(x=lambda i,r:r.x+d*(i!=0)))["body"],want)
    def test_timestamp_reordering(self):
        self.assertEqual(set(outcome(BASELINE[:1]+tuple(reversed(BASELINE[1:4]))+BASELINE[4:]).values()),{U})
    def test_only_observer_missing(self):
        self.assertEqual(tuple(outcome(edit(x=lambda i,r:None if i==2 else r.x)).values()),(P,P,U))
    def test_nonfinite_command_is_not_zero(self):
        self.assertEqual(tuple(outcome(edit(cmd_v=lambda i,r:float("nan") if i==0 else 0.)).values()),(U,P,P))
if __name__=="__main__":unittest.main()
