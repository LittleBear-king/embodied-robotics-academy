from itertools import permutations
import unittest
from model import apply,cases

class Verify(unittest.TestCase):
    def test_receipts(self):
        r=list(cases())
        self.assertEqual(len(r),14)
        for name,a,b in r:
            with self.subTest(case=name):
                self.assertEqual(a,b)

    def test_marker_order_and_lower_independence(self):
        base={"/":("dir",None,"r"),"/p":("dir",None,"b"),
              "/p/a":("file","old","b"),"/p/ac":("file","near","b"),
              "/pre":("file","neighbor","b")}
        rows=[("opaque","/p",None),("file","/p/a","new"),("file","/p/b","fresh")]
        for seq in permutations(rows):
            tree=apply(base,seq,"t")
            self.assertEqual(set(tree),{"/","/p","/p/a","/p/b","/pre"})
            self.assertEqual(tree["/p/a"],("file","new","t"))
        self.assertEqual(base["/p/a"],("file","old","b"))
        self.assertIn("/p/ac",base)
        only=apply(base,[("hide","/p/a",None)],"t")
        self.assertIn("/p/ac",only)
        self.assertNotIn("/p/a",only)

    def test_restore_only_by_new_view(self):
        base={"/":("dir",None,"r"),"/x":("file","hold","b")}
        hidden=apply(base,[("hide","/x",None)],"h")
        self.assertNotIn("/x",hidden)
        self.assertNotIn("/x",apply(hidden,[],"later"))
        self.assertEqual(apply(base,[],"alternate"),base)
        self.assertEqual(apply(hidden,[("file","/x","new")],"later")["/x"],
                         ("file","new","later"))
