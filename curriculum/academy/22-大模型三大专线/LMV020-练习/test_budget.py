from unittest import TestCase,main
from budget import *
class T(TestCase):
    def test_baseline(self):
        r=audit(load());self.assertEqual((r["covered_upper_mm"],r["total_upper_mm"],r["verdict"]),("3",None,"unconfirmed"))
    def test_completed(self):
        d=load();d["entries"][-1]["value"]=2
        self.assertEqual((audit(d)["total_upper_mm"],audit(d)["verdict"]),("5","within_budget"))
    def test_over(self):
        d=load();d["entries"][-1]["value"]=3
        self.assertEqual(audit(d)["verdict"],"not_certified")
    def test_radius(self):
        d=load();d["lever_mm"]=500
        self.assertEqual(audit(d)["terms_mm"]["frame rotation"],"2")
    def test_bad_units(self):
        d=load();d["entries"][0]["unit"]="degrees"
        with self.assertRaises(ValueError):audit(d)
    def test_duplicate(self):
        d=load();d["entries"].append(d["entries"][0])
        with self.assertRaises(ValueError):audit(d)
    def test_bad_provenance(self):
        d=load();d["parents"]=[]
        with self.assertRaises(ValueError):audit(d)
    def test_sign(self):
        d=load();d["entries"][-1]["value"]=-1
        with self.assertRaises(ValueError):audit(d)
if __name__=="__main__":main()
