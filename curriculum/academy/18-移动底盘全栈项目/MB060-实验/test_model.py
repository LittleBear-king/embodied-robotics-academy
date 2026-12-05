from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import reveal,load,assess


class Audit(TestCase):
    def test_frozen(self):
        c,b,e=load()
        g=reveal(c,b)
        a,d,w,k=[assess(c,g,e[x]) for x in ('biased_narrow','drift','biased_wide','gaps')]
        self.assertEqual((a['cover'],w['cover'],a['mean_halfwidth'],w['mean_halfwidth']),(0,5,1,2))
        self.assertEqual((a['absolute_mae'],w['absolute_mae'],a['relative_mae'],w['relative_mae']),(2,2,0,0))
        self.assertEqual((d['relative_mae'],d['cover']),(1,2))
        self.assertEqual((k['absolute_points'],k['relative_pairs'],k['coverage_points'],k['unknown_coverage']),(4,2,3,2))

    def test_oracle(self):
        c,b,_=load()
        g=reveal(c,b)
        gs=g['positions']
        for shape,w,h in product(product((None,-1,0,2),repeat=5),(0,1,2),(1,2)):
            vals={str(t):[gx+delta,w] for (t,gx),delta in zip(gs.items(),shape) if delta is not None}
            result=assess(dict(c,span=h),g,dict(era='o1',points=vals))
            covers=sum(x-r<=gs[t]<=x+r for t,(x,r) in vals.items())
            dif=[abs((vals[str(t+h)][0]-vals[str(t)][0])-(gs[str(t+h)]-gs[str(t)]))
                 for t in range(5-h) if {str(t),str(t+h)}<=vals.keys()]
            self.assertEqual(result['cover'],covers)
            self.assertEqual(result['relative_pairs'],len(dif))
            self.assertEqual(result['relative_mae'],F(sum(dif),len(dif)) if dif else None)

    def test_scope_and_seal(self):
        c,b,e=load()
        with self.assertRaises(ValueError):
            reveal(c,b+b' ')
        g=reveal(c,b)
        self.assertEqual(assess(c,g,dict(e['gaps'],era='o2')),{'state':'incomparable_era'})
        self.assertEqual(assess(dict(c,span=0),g,e['gaps']),{'state':'invalid_contract'})
        self.assertIsNone(assess(c,g,dict(era='o1',points={}))['coverage_known'])
