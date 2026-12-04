from itertools import product
import unittest
from model import apply, cases, report

class TestRoots(unittest.TestCase):
    def test_receipts(self):
        result=list(cases())
        self.assertEqual(len(result),14)
        for label,got,want in result:
            with self.subTest(case=label):
                self.assertEqual(got,want)
    def test_subtree_segment_boundary(self):
        for p,q in product(("a","ab","abc"),repeat=2):
            if p==q:
                continue
            root={"/":("dir",None,"root")}
            a,b="/"+p,"/"+q
            base=apply(root,[(a,"dir",None),(b,"dir",None),
                             (a+"/x","file","a"),(b+"/x","file","b")],"base")
            result=apply(base,[(a,"remove",None)],"top")
            self.assertEqual(set(result),{"/",b,b+"/x"})
            self.assertEqual(set(report(base,result)),{a,a+"/x"})
    def test_base_unchanged_after_rejection(self):
        root={"/":("dir",None,"root")}
        with self.assertRaisesRegex(ValueError,"PARENT"):
            apply(root,[("/okay","dir",None),("/absent/x","file","x")],"top")
        self.assertEqual(list(root),["/"])
