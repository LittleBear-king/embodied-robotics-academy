import unittest
from lab import *
class Snapshots(unittest.TestCase):
    def test_rebuild_and_reasons(self):
        before,after=build("r1","train"),build("r2","train")
        self.assertEqual(diff(before,after),dict(kept=["internal","short"],changed=["alignment"],
                                                added=[],removed=["old-only"]))
        self.assertEqual(after["chosen"]["alignment"]["roots"],["B"])
        self.assertEqual(after["rejected"]["mixed-v1"],["A:denied"])
    def test_unknown_missing_different(self):
        r=build("r2","train")["rejected"]
        self.assertEqual((r["unclear-v1"],r["missing-v1"]),(["E:unknown"],["F:missing"]))
    def test_scope(self):
        self.assertIn("internal",build("r2","train")["chosen"])
        self.assertEqual(build("r2","publish")["rejected"]["internal-v1"],["C:unknown"])
    def test_digest_stable(self):
        self.assertEqual(build("r1","train"),build("r1","train",dict(reversed(list(CATALOG.items())))))
        self.assertNotEqual(build("r1","train")["digest"],build("r2","train")["digest"])
    def test_no_provenance(self):
        with self.assertRaises(ValueError): build("r1","train",{"x":[("v",[])]})
    def test_multi_reason_sort(self):
        r=build("r2","train",{"x":[("v",["E","A","F"])]})
        self.assertEqual(r["rejected"]["v"],["A:denied","E:unknown","F:missing"])
    def test_scope_diff_reject(self):
        with self.assertRaises(ValueError): diff(build("r1","train"),build("r1","publish"))
if __name__=="__main__":unittest.main()
