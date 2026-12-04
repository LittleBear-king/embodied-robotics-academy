from itertools import product,combinations
import unittest
from model import event,fixture,replay

class Replay(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_no_duplicates_after_boundaries(self):
        f=self.f
        steps=[event(f,k) for k in ("submit","stage","commit")]
        for i in range(4):
            a=replay(f,steps[:i]+[("restart",)]+steps+[event(f,"receipt")])
            self.assertEqual((a["effect"],a["phase"],a["history"][-1]),(1,"committed",f["result"]))

    def test_independent_subsequence(self):
        f=self.f
        target=("submit","stage","commit")
        for word in product((*target,"restart","receipt"),repeat=5):
            steps=[("restart",) if k=="restart" else event(f,k) for k in word]
            success=any(tuple(word[i] for i in idx)==target for idx in combinations(range(5),3))
            r=replay(f,steps)
            self.assertEqual(r["effect"],int(success))
            self.assertEqual(r["phase"]=="committed",success)

    def test_out_of_order(self):
        f=self.f
        r=replay(f,[event(f,k) for k in ("commit","submit","commit","stage","receipt")])
        self.assertEqual((r["phase"],r["effect"],r["history"][-1]),("staged",0,"precondition-missing"))

    def test_payload_and_scope_bound(self):
        f=self.f
        s=[event(f,"submit"),event(f,"stage")]
        for patch in (dict(value="bad"),dict(scope="outside"),dict(request="other")):
            r=replay(f,s+[event(f|patch,"commit")])
            self.assertEqual((r["phase"],r["effect"],r["history"][-1]),("staged",0,"identity-conflict"))

    def test_uncertainty_admits_no_commit(self):
        f=self.f
        for pre in ([],["submit","stage","commit"]):
            r=replay(f,[event(f,k) for k in pre+["uncertain","submit","stage","commit","receipt"]])
            self.assertEqual((r["phase"],r["effect"],r["history"][-1]),("ambiguous",int(bool(pre)),"evidence-gap"))

    def test_committed_reply_after_restart(self):
        f=self.f
        r=replay(f,[event(f,k) for k in ("submit","stage","commit")]+[("restart",),event(f,"submit")])
        self.assertEqual(r["history"][-1],f["result"])
        self.assertFalse(r["installed"])
