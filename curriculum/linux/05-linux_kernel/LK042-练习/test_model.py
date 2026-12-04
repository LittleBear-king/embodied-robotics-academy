import unittest
from itertools import product
from model import load_fixture, report, walk

class TestPath(unittest.TestCase):
    def test_examples(self):
        out=report()
        expected={
          "relative_a":("ok","an",0), "relative_b":("ok","bn",0),
          "absolute":("ok","bn",0), "jump_parent":("ok","bn",1),
          "relative_target_base":("ok","an",1), "file_trailing":("not_directory",None,0),
          "final_link":("ok","j",0), "forced_directory":("ok","i",1),
          "target_trailing":("not_directory",None,1), "missing_before_parent":("missing_component",None,1),
          "quiet":("search_denied",None,0), "loop":("link_budget",None,4),
          "clamp":("ok","rn",0), "empty":("empty",None,0), "absolute_link":("ok","bn",1)}
        for k,want in expected.items():
            got=out[k]
            self.assertEqual((got["status"],got["node"],got["followed"]),want)

    def test_walk_order(self):
        steps=report()["jump_parent"]["trail"]
        self.assertEqual(steps,[["r","a","a"],["a","jump","j"],["a","..","r"],["r","b","b"],
                                ["b","inner","i"],["i","..","b"],["b","note","bn"]])
        self.assertNotEqual(report()["relative_a"]["node"],report()["jump_parent"]["node"])

    def test_explicit_start_matrix(self):
        tree=load_fixture()["tree"]
        expected={"a":"an","b":"bn","r":"rn"}
        prefixes={"a":"/a/","b":"/b/","r":"/"}
        for start,ancestor,dots,separators in product(expected,expected,range(5),range(1,5)):
            rel=("./"*dots)+"note"
            abs_path=prefixes[ancestor]+("/"*separators)+rel
            self.assertEqual(walk(tree,start,rel)["node"],expected[start])
            self.assertEqual(walk(tree,start,abs_path)["node"],expected[ancestor])

    def test_link_budget(self):
        tree=load_fixture()["tree"]
        for n in range(8):
            z=walk(tree,"r","a/twist",limit=n)
            self.assertEqual(z["status"],"link_budget")
            self.assertEqual(z["followed"],n)
        self.assertEqual(walk(tree,"r","a/jump",limit=0,follow_final=False)["node"],"j")
        self.assertEqual(walk(tree,"r","a/jump/",limit=0,follow_final=False)["status"],"link_budget")

    def test_fail_not_repaired(self):
        tree=load_fixture()["tree"]
        for path,expected in (("a/note/../.", "not_directory"),
                              ("a/doesnotexist/../note", "missing_component"),
                              ("quiet/../note", "search_denied")):
            self.assertEqual(walk(tree,"r",path)["status"],expected)
        self.assertEqual(walk(tree,"an","note")["status"],"bad_start")
        self.assertEqual(walk(tree,"an","/note")["node"],"rn")

    def test_bad_contract(self):
        tree=load_fixture()["tree"]
        for kwargs in ({"limit":-1},{"limit":True},{"follow_final":1}):
            with self.assertRaisesRegex(ValueError,"contract"):
                walk(tree,"r","note",**kwargs)
        with self.assertRaisesRegex(ValueError,"contract"):
            walk(tree,"r","no\x00te")

if __name__ == "__main__":
    unittest.main()
