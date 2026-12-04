from itertools import product
import unittest
from model import fixture,measure

class IntervalTest(unittest.TestCase):
    def setUp(self):
        self.f=fixture()
        self.c=self.f["context"]
        self.r=self.f["receipts"][0]

    def test_reference(self):
        f=self.f
        self.assertEqual(measure(self.c,f["wait"],f["pressure"],f["receipts"]),
                         dict(wait=9,pressure=10,overlap=6,direct=2,rejected=2))

    def test_independent_cell_world(self):
        c=self.c|dict(end=4)
        sets=[{i for i,b in enumerate(mask) if b} for mask in product((False,True),repeat=4)]
        for w,p,d in product(sets,repeat=3):
            # Reverse order and repeat a first slot to exercise union/normalization.
            chunks=lambda s:[(i,i+1) for i in sorted(s,reverse=True)]+([(min(s),min(s)+1)] if s else [])
            rs=[self.r|dict(at=x) for x in chunks(d)]
            got=measure(c,chunks(w),chunks(p),rs)
            self.assertEqual(got,dict(wait=len(w),pressure=len(p),overlap=len(w&p),direct=len(w&d),rejected=0))

    def test_overlap_is_not_proof(self):
        r=measure(self.c,[(2,5)],[(2,5)],[])
        self.assertEqual((r["overlap"],r["direct"]),(3,0))
        r=measure(self.c,[(2,5)],[],[self.r|dict(at=[2,5])])
        self.assertEqual((r["overlap"],r["direct"]),(0,3))

    def test_scope_single_field(self):
        for k in ("request","thread","scope","clock","kind"):
            r=self.r|{"at":[2,5],k:"wrong"}
            hit=measure(self.c,[(2,5)],[(2,5)],[r])
            self.assertEqual((hit["direct"],hit["rejected"]),(0,1))

    def test_union_and_boundary(self):
        w=[(1,3),(2,4),(4,5)]
        p=[(3,6),(3,6),(5,7)]
        z=measure(self.c,w,p,[self.r|dict(at=[5,6])])
        self.assertEqual(z,dict(wait=4,pressure=4,overlap=2,direct=0,rejected=0))

    def test_refuse_bad_intervals(self):
        for b in ((-1,2),(2,21),(3,3),(True,4),(4,3)):
            with self.assertRaises(ValueError):
                measure(self.c,[b],[],[])
