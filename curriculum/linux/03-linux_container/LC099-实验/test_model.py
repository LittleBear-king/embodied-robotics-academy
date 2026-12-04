import unittest
from itertools import product
from model import fixture, verify

class TestCleanup(unittest.TestCase):
    def test_fixed(self):
        f = fixture()
        exp = {"verdict":"hold","objects":{"a":"stable-absent","b":"late-completion","c":"stable-retained","d":"stable-retained"},"out":[],"unrequested":[]}
        self.assertEqual(verify(**f), exp)
        self.assertEqual(verify(**{k:v[::-1] if isinstance(v,list) else v for k,v in f.items()}), exp)
        done = dict(f, after=f["again"])
        self.assertEqual(verify(**done)["verdict"], "accept")
        self.assertEqual(verify(**dict(done, requested=["a"]))["unrequested"], ["b"])
        self.assertEqual(verify(**dict(done, requested=["a","b","d"]))["verdict"], "reject")
        wrong = [r if r[0] != "c" else ["c","present","changed"] for r in f["again"]]
        self.assertEqual(verify(**dict(done, again=wrong))["objects"]["c"], "retention-violation")
        with self.assertRaises(ValueError):
            verify(**dict(f, after=f["after"] + f["after"][:1]))
        with self.assertRaises(ValueError):
            verify(**dict(f, requested=["a","z"]))

    def test_grid(self):
        labels = ("missing","absent","present","pending")
        own = [["a","run","temporary","A"],["b","run","protected","B"]]
        for p,q,r,s in product(labels, repeat=4):
            def frame(x,y):
                return [[i,st,None if st=="absent" else tag] for i,st,tag in (("a",x,"A"),("b",y,"B")) if st!="missing"]
            bad = q in ("absent","pending") or s in ("absent","pending") or (p=="absent" and r in ("present","pending"))
            for req in ([],["a"],["b"],["a","b"]):
                want = "reject" if bad or "b" in req else ("accept" if q==s=="present" and p==r=="absent" and "a" in req else "hold")
                self.assertEqual(verify("run",own,req,frame(p,q),frame(r,s))["verdict"], want)
