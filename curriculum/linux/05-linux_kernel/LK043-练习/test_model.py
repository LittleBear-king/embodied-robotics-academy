import itertools
import unittest
from model import PaperNames, report

class TestDirectory(unittest.TestCase):
    def test_examples(self):
        c=report()
        n=c["negative_then_publish"]["returns"]
        self.assertEqual(n[0],{"state":"unknown","reason":"cold"})
        self.assertEqual((n[1]["state"],n[2]["source"]),("negative","hit"))
        self.assertEqual(n[4],{"state":"unknown","reason":"stale"})
        self.assertEqual((n[5]["state"],n[5]["source"]),("positive","revalidate"))
        a=c["aliases"]
        self.assertEqual((a["returns"][2]["entity"],a["returns"][3]["entity"]),(1,1))
        self.assertEqual(a["returns"][5]["tag"],"calibrated")
        self.assertEqual(a["returns"][5]["source"],"hit")
        self.assertEqual((a["returns"][7]["state"],a["returns"][8]["state"]),("negative","positive"))
        self.assertEqual(a["final"]["links"],{1:1})
        self.assertEqual(c["same_basename"]["returns"][-1]["entity"],2)
        self.assertEqual(c["rebind"]["returns"][5]["reason"],"stale")
        self.assertEqual([x["entity"] for x in c["rebind"]["returns"][6:]],[2,1])
        self.assertEqual(c["evict"]["returns"][-1]["source"],"cold")

    def test_negative_matrix(self):
        n=0
        for lookup,action,other,evict,generation in itertools.product("AB","AB",(False,True),(False,True),range(4)):
            m=PaperNames()
            key="z"
            m.step("lookup",lookup,key)
            for i in range(generation):
                m.step("create",action,f"n{i}","tag")
            m.step("create",action,"other" if other else key,"tag")
            present=lookup==action and not other
            if evict:
                m.step("evict",lookup,key)
            r=m.step("lookup",lookup,key)
            self.assertEqual(r["state"],"positive" if present else "negative")
            self.assertEqual(r["source"],"cold" if evict else "revalidate" if lookup==action else "hit")
            n+=1
        self.assertEqual(n,64)

    def test_unlink_release_permutations(self):
        names=(("A","x"),("B","y"),("A","z"))
        for order in itertools.permutations(names):
            m=PaperNames()
            i=m.step("create","A","x","v")
            m.step("link","A","x","B","y")
            m.step("link","B","y","A","z")
            self.assertEqual(m.snapshot()["links"],{i:3})
            for p,(d,b) in enumerate(order):
                m.step("lookup",d,b)
                m.step("unlink",d,b)
                self.assertEqual(m.step("lookup",d,b)["state"],"negative")
                self.assertEqual(m.snapshot()["links"],{i:2-p} if p<2 else {})

    def test_cache_observation_is_not_lookup(self):
        m=PaperNames()
        m.step("create","A","x","v")
        self.assertEqual(m.step("cache","A","x")["state"],"unknown")
        self.assertEqual(m.step("cache","A","x")["state"],"unknown")
        self.assertEqual(m.step("lookup","A","x")["state"],"positive")

    def test_metadata_is_entity_scoped(self):
        m=PaperNames()
        m.step("create","A","one","v")
        m.step("link","A","one","B","two")
        self.assertEqual(m.step("lookup","B","two")["tag"],"v")
        epoch=dict(m.epoch)
        m.step("tag","A","one","edit")
        self.assertEqual(m.epoch,epoch)
        self.assertEqual(m.step("lookup","B","two")["tag"],"edit")
        self.assertEqual(m.step("lookup","B","two")["source"],"hit")

    def test_failed_changes(self):
        m=PaperNames()
        m.step("create","A","x","v")
        old=m.snapshot()
        for action in (("create","A","x","plus"),("link","A","missing","B","x"),
                       ("link","A","x","A","x"),("tag","B","missing","q"),
                       ("unlink","B","x"),("lookup","B","dir/file")):
            with self.assertRaises(ValueError):
                m.step(*action)
            self.assertEqual(m.snapshot(),old)
        self.assertEqual(m.step("create","B","x","v2"),2)

if __name__=="__main__":
    unittest.main()
