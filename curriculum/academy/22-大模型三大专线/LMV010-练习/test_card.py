from unittest import TestCase,main
from card import *
class T(TestCase):
    def test_base(self):
        r=audit(load());self.assertEqual(r["counts"],dict(pairable=1,reject=3,uncertain=3))
        self.assertEqual([x["status"] for x in r["cases"]],["pairable","reject","reject","uncertain","uncertain","uncertain","reject"])
    def test_mixed_reasons(self):
        q=audit(load())["cases"][2]
        self.assertEqual((q["hard"],q["soft"]),(["required_modality_missing"],["no_common_clock"]))
    def test_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"timing claim"): audit([dict(load()[3],lag=[6,7])])
    def test_exact_edge(self):
        self.assertEqual(audit([dict(load()[0],lag=[12,12])])["cases"][0]["status"],"pairable")
    def test_missing_clock(self):
        with self.assertRaises(ValueError): audit([dict(load()[0],lag=None)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit(load()+load()[:1])
    def test_bool_bound(self):
        with self.assertRaises(ValueError): audit([dict(load()[0],lag=[False,12])])
    def test_no_evidence(self): self.assertEqual(audit([])["planned"],0)
if __name__=="__main__": main()
