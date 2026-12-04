from unittest import TestCase,main
from audit_split import *
class T(TestCase):
    def test_base(self):
        r=audit(load())
        self.assertEqual(r["same_episode"],[["sim-01","alpha"]])
        self.assertEqual(r["interval_overlaps"],[{"episode":["sim-01","alpha"],"clips":["a0","a1"],"shared_ticks":[2,3]}])
        self.assertEqual([x["pose"] for x in r["pose_matches"]],[[2,3],[4,5]])
    def test_disjoint_same_episode(self):
        r=load();r[1]["start"]=3
        self.assertEqual(audit(r)["interval_overlaps"],[])
        self.assertEqual(audit(r)["same_episode"],[["sim-01","alpha"]])
    def test_unrelated_same_pose(self):
        r=audit([load()[0],load()[3]])
        self.assertEqual((r["same_episode"],r["interval_overlaps"]),([],[]))
        self.assertEqual(r["pose_matches"][0]["pose"],[2,3])
    def test_repaired(self):
        r=load();r[1]["split"]=r[2]["split"]="train"
        self.assertEqual(audit(r)["same_episode"],[])
    def test_order(self): self.assertEqual(audit(load()),audit(reversed(load())))
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit(load()+load()[:1])
    def test_bad_bool_pose(self):
        r=load();r[0]["poses"][0][0]=True
        with self.assertRaises(ValueError): audit(r)
    def test_origin_namespace(self):
        r=load();r[3]["episode"]="alpha"
        self.assertEqual(audit([r[0],r[3]])["same_episode"],[])
if __name__=="__main__": main()
