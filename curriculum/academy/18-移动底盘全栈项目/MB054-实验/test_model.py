from fractions import Fraction as F
from itertools import combinations_with_replacement,product
from unittest import TestCase
from model import assess,load


class Audit(TestCase):
    def test_labels(self):
        c=load()
        reports={key:assess(dict(c['base'],**patch)) for key,patch in c['variants'].items()}
        self.assertEqual(reports['rotation']['status'],'compatible')
        self.assertEqual(reports['rotation']['yaw_prediction'],(2,2))
        self.assertEqual(reports['inside_edge']['status'],'compatible')
        self.assertEqual(reports['touch_edge']['status'],'ambiguous')
        self.assertEqual(reports['overlap']['status'],'ambiguous')
        for key in ('wrong_window','wrong_frame','stale','command_only'):
            self.assertEqual(reports[key],{'status':'uncomparable'})
        r='wheel_relation_mismatch'
        f='external_observation_failure'
        for key,expected in [('no_witness',[r,f]),('wheel_relation',[r]),('external_fault',[f]),('both',[r,f]),('neither',[]),('not_independent',[r,f])]:
            self.assertEqual(reports[key]['status'],'incompatible')
            self.assertEqual(reports[key]['remaining'],expected)
        self.assertFalse(reports['not_independent']['witness_used'])

    def test_corner_and_halfgrid_oracle(self):
        vals=list(combinations_with_replacement(range(-2,3),2))
        base=load()['base']
        for l,r,e in product(vals,repeat=3):
            corners=[F(a+b,2)-c for a,b,c in product(l,r,e)]
            lo,hi=min(corners),max(corners)
            hits=[-2<=i<=2 for i in range(int(2*lo),int(2*hi)+1)]
            label='compatible' if all(hits) else 'ambiguous' if any(hits) else 'incompatible'
            out=assess(dict(base,left=l,right=r,external=e))
            self.assertEqual(out['residual'],(lo,hi))
            self.assertEqual(out['status'],label)

    def test_unknown_and_touching_witness(self):
        base=load()['base']
        self.assertEqual(assess(dict(base,external=None)),{'status':'uncomparable'})
        self.assertEqual(assess(dict(base,external_era='o2')),{'status':'uncomparable'})
        self.assertEqual(assess(dict(base,external_independent=False)),{'status':'uncomparable'})
        out=assess(dict(base,witness=[0,2],witness_contract=True))
        self.assertEqual(len(out['remaining']),2)
