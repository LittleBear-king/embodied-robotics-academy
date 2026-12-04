import unittest
from walk import make,score
class Audits(unittest.TestCase):
    def test_matrix(self):
        expected={"nominal":"pass","stand":"fail","backward":"fail","skate":"fail","stale":"insufficient","fall":"fail","interrupted":"not_applicable"}
        for f in ("duck","quad"):
            for s,v in expected.items():
                with self.subTest(form=f,scene=s):self.assertEqual(score(list(make(s,f)))["verdict"],v)
    def test_analytic(self):
        r=score(list(make("nominal","duck")))
        self.assertEqual((r["progress_m"],r["min_landings"],r["peak_stance_x_mps"]),(.2,5,0))
    def test_dropped(self):
        r=list(make("nominal","duck")); del r[25];self.assertEqual(score(r)["reason"],"length")
    def test_time_shift(self):
        r=list(make("nominal","quad"));r[50]["time_s"]+=.01;self.assertEqual(score(r)["reason"],"clock")
    def test_nan(self):
        r=list(make("nominal","duck"));r[8]["foot_x_m_L"]=float("nan");self.assertEqual(score(r)["reason"],"nonfinite")
        del r[8]["foot_x_m_L"];self.assertEqual(score(r)["reason"],"schema")
    def test_false_flags(self):
        r=list(make("nominal","quad"));r[8]["touch_FL"]=.2;self.assertEqual(score(r)["reason"],"contact_encoding")
    def test_global_shift(self):
        r=list(make("nominal","duck"))
        for a in r:a["x_m"]+=12;a["y_m"]-=4
        self.assertEqual(score(r)["verdict"],"pass")
if __name__=="__main__":unittest.main()
