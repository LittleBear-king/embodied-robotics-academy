import unittest
from lab import *
class Conservation(unittest.TestCase):
    def test_opening(self):
        r=window(EVENTS,[1,4])[0]; self.assertEqual((r["opening"],r["closing"]),(1,3))
    def test_rate_reversal(self):
        r=window(EVENTS,[1,4,7]);
        self.assertEqual((r[0]["offered"],r[0]["completed"]),(3,0))
        self.assertEqual((r[1]["offered"],r[1]["completed"]),(1,2))
    def test_cancel_not_complete(self):
        r=window(EVENTS,[7,10])[0]
        self.assertEqual((r["canceled"],r["completed"],r["closing"]),(1,1,0))
    def test_half_open(self):
        a,b=window(EVENTS,[7,10,11]); self.assertEqual((a["admitted"],b["admitted"]),(0,1))
    def test_merge(self):
        a,b=window(EVENTS,[1,4,7]); c=window(EVENTS,[1,7])[0]
        self.assertEqual((c["opening"],c["closing"]), (a["opening"],b["closing"]))
        for k in ["offered","admitted","rejected","completed","canceled"]:
            self.assertEqual(c[k],a[k]+b[k])
    def test_invalid(self):
        with self.assertRaises(ValueError):window([(0,"q","complete")],[0,1])
    def test_duplicate(self):
        with self.assertRaises(ValueError):window([(0,"q","arrive"),(0,"q","arrive")],[0,1])
if __name__=="__main__":unittest.main()
