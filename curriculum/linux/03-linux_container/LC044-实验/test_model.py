from itertools import permutations
import unittest
from model import cases,replay

class Proof(unittest.TestCase):
    def test_fixtures(self):
        r=list(cases())
        self.assertEqual(len(r),9)
        for n,a,b in r:
            with self.subTest(case=n):
                self.assertEqual(a,b)
    def test_start_is_pinned_to_create_not_later_edit(self):
        seq=[("edit",None,"v2"),("create","A",None),("start","A","allow")]
        for p in permutations(seq):
            got=replay(p)
            names=[e[0] for e in p]
            c,s,e=map(names.index,("create","start","edit"))
            self.assertEqual(got[-2],[["A","v2" if e<c else "v1"]] if c<s else [])
    def test_cleanup_requires_workload_to_stop(self):
        ordered=[("create","A",None),("start","A","allow"),("exit","A",255),("delete","A",None)]
        for p in permutations(ordered):
            got=replay(p)
            self.assertEqual(bool(got[-1]),list(p)==ordered)
            self.assertEqual(got[-3],["shared-calibration"])
