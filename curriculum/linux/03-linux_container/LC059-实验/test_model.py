from itertools import product
import unittest
from model import load,reconcile


class Checks(unittest.TestCase):
    def test_examples(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=reconcile(f)
                self.assertEqual([r[k] for k in ("end","trace","proposals")],f["expect"])
                self.assertEqual(r["external_sends"],0)

    def test_grid(self):
        rows=[(8,"applied","blue"),(8,"not-applied","green"),(7,"applied","blue"),
              (8,"unknown",None),(8,"applied","green")]
        for prior, symbols in product((0,1,2),product("PNOUC",repeat=3)):
            indexes=[i for i,s in enumerate(symbols) if s in "PC"]
            negatives=[i for i,s in enumerate(symbols) if s=="N"]
            if len(negatives)>2-prior:
                indexes.append(negatives[2-prior])
            stop=min(indexes,default=3)
            expected={"P":"close","N":"exhausted-actions","C":"conflict"}
            used=min(stop+1,3)
            proposal_n=sum(i<stop for i in negatives)
            r=reconcile(dict(already=prior,snapshots=[rows["PNOUC".index(s)] for s in symbols]))
            self.assertEqual([r["end"],len(r["trace"]),len(r["proposals"]),r["external_sends"]],
                             [expected[symbols[stop]] if stop<3 else "exhausted-observations",used,proposal_n,0])
            self.assertTrue(all(p[1]==["caption",8,"blue"] for p in r["proposals"]))

    def test_no_restart_reset(self):
        with self.assertRaises(ValueError):
            reconcile(dict(already=-1,snapshots=[]))

if __name__=="__main__":
    unittest.main()
