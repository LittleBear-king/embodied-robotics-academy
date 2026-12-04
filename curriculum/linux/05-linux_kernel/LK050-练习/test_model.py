import itertools
import unittest
from model import BASE, TARGET, PaperDisk, checksum, commit, recovery, report

PARTS=(("home.data",11),("home.idx",101),("journal.data",11),("journal.idx",101),("journal.commit",commit()))

class TestDisk(unittest.TestCase):
    def test_ordered_each_cut(self):
        cards=report()["ordered_redo"]
        self.assertEqual([x["recovery"]["decision"] for x in cards],["old"]*4+["replay_new"]*5)
        self.assertEqual(cards[6]["cut"]["overlay"]["home.data"],11)
        self.assertNotIn("home.idx",cards[6]["cut"]["overlay"])
        self.assertEqual(cards[6]["recovery"]["home"],TARGET)

    def test_equal_live_different_stable(self):
        c=report()
        a,b,d=[c[k][-1] for k in ("buffer_only","only_half_persisted","unjournaled_both_persisted")]
        self.assertEqual(a["live"],b["live"])
        self.assertEqual(b["live"],d["live"])
        self.assertEqual([x["recovery"]["decision"] for x in (a,b,d)],["old","mixed_home_without_commit","checkpoint_new"])

    def test_marker_and_wrong_identity(self):
        bad=report()["unsafe_order"][-1]
        self.assertEqual(bad["recovery"],{"decision":"incomplete_body","home":None})
        self.assertEqual(recovery(bad["cut"],"B8")["decision"],"wrong_base")
        good={k:v for k,v in PARTS}
        good["journal.idx"]=999
        self.assertEqual(recovery({"base":"B7","overlay":good},"B7")["decision"],"bad_digest")
        good["journal.commit"]="T7:"+checksum(11,999)
        self.assertEqual(recovery({"base":"B7","overlay":good},"B7")["decision"],"unexpected_new_pair")
        good["journal.commit"]="old:"+checksum(11,999)
        self.assertEqual(recovery({"base":"B7","overlay":good},"B7")["decision"],"wrong_commit")

    def test_overlay_mask_reference(self):
        n=0
        for mask in itertools.product((False,True),repeat=5):
            disk=PaperDisk("B7")
            for k,v in PARTS:
                disk.write(k,v)
            disk.persist([k for (k,_),present in zip(PARTS,mask) if present])
            h0,h1,b0,b1,m=mask
            expected=("replay_new" if b0 and b1 else "incomplete_body") if m else (
                     "checkpoint_new" if h0 and h1 else "old" if not h0 and not h1 else "mixed_home_without_commit")
            self.assertEqual(recovery(disk.cut(),"B7")["decision"],expected)
            n+=1
        self.assertEqual(n,32)

    def test_cut_branch_not_mutated(self):
        d=PaperDisk("B7")
        one=d.cut()
        d.write("home.data",11)
        d.persist(["home.data"])
        self.assertEqual(recovery(one,"B7")["home"],BASE)
        self.assertEqual(recovery(d.cut(),"B7")["decision"],"mixed_home_without_commit")
        self.assertEqual(BASE,{"home.data":10,"home.idx":100})

    def test_bad_persist_unchanged(self):
        d=PaperDisk("B7")
        d.write("home.data",11)
        for keys in (["home.data","home.idx"],["home.data","home.data"]):
            with self.assertRaisesRegex(ValueError,"persist receipt"):
                d.persist(keys)
            self.assertFalse(d.cut()["overlay"])
            self.assertEqual(d.live()["home.data"],11)

if __name__=="__main__":
    unittest.main()
