"""Synthetic static bench evidence only, never a permission for physical work."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

SCOPES = frozenset(('supply','storage','mechanical','external'))
SIDES = frozenset(('left','right'))

@dataclass(frozen=True)
class Scope:
    name: str
    covered: bool | None
    assembly: str = 'paper-A-v2'
    witness: str = 'paper-review-v1'

@dataclass(frozen=True)
class Dimension:
    side: str
    value: int
    radius: int
    assembly: str = 'paper-A-v2'
    gauge: str = 'paper-gauge-v1'
    unit: str = 'paper-um-v1'

ALL = tuple(Scope(x,True) for x in sorted(SCOPES))
BOTH = (Dimension('left',104,2), Dimension('right',116,3))

def compare(v,u,lo,hi):
    a,b = v-u,v+u
    if b<lo or a>hi:
        return 'paper-conflict'
    if lo<=a<=b<=hi:
        return 'paper-within'
    return 'uncertain-overlap'

def evaluate(scopes, dims):
    names = {s.name for s in scopes}
    sides = {d.side for d in dims}
    if (len(names)!=len(scopes) or not names<=SCOPES or len(sides)!=len(dims) or not sides<=SIDES
        or any(s.assembly!='paper-A-v2' or s.witness!='paper-review-v1'
           or (s.covered is not None and type(s.covered) is not bool) for s in scopes)
        or any(d.assembly!='paper-A-v2' or d.gauge!='paper-gauge-v1' or d.unit!='paper-um-v1'
           or type(d.value) is not int or type(d.radius) is not int or d.radius<0 for d in dims)):
        raise ValueError('paper-contract')
    if any(s.covered is False for s in scopes):
        documentation = 'documented-gap'
    elif names!=SCOPES or any(s.covered is None for s in scopes):
        documentation = 'documentation-unknown'
    else:
        documentation = 'paper-coverage-only'
    by_side = {d.side:compare(d.value,d.radius,100,120) for d in dims}
    geometry = ('paper-conflict' if 'paper-conflict' in by_side.values() else
        'paper-within' if sides==SIDES and set(by_side.values())=={'paper-within'} else 'geometry-unknown')
    return {'documentation':documentation,'dimensions':by_side,'geometry':geometry,
            'physical_work_authorized':False,'dynamic_test_observed':False}

def report():
    return {'synthetic':True,
            'base':evaluate(ALL,BOTH),
            'partial':evaluate(ALL[:3],BOTH),
            'overlap':evaluate(ALL,(BOTH[0],replace(BOTH[1],value=119))),
            'conflict':evaluate(ALL,(replace(BOTH[0],value=96,radius=2),)),
            'gap':evaluate((replace(ALL[0],covered=False),*ALL[1:]),BOTH),
            'edge':evaluate(ALL,(replace(BOTH[0],value=102),BOTH[1]))}

class Tests(unittest.TestCase):
    def test_independent_grid(self):
        n=0
        for v,u,lo in product(range(-3,9),range(4),range(-2,3)):
            people = set(range(v-u,v+u+1))
            criterion = set(range(lo,lo+4))
            status = ('paper-within' if people<=criterion else
                      'paper-conflict' if people.isdisjoint(criterion) else 'uncertain-overlap')
            self.assertEqual(compare(v,u,lo,lo+3),status)
            n+=1
        self.assertEqual(n,240)
    def test_examples(self):
        r=report()
        self.assertEqual(r['base']['geometry'],'paper-within')
        self.assertEqual(r['edge']['geometry'],'paper-within')
        self.assertEqual(r['overlap']['dimensions']['right'],'uncertain-overlap')
        self.assertEqual(r['conflict']['geometry'],'paper-conflict')
    def test_axes_independent(self):
        r=report()
        self.assertEqual(r['partial']['geometry'],'paper-within')
        self.assertEqual(r['partial']['documentation'],'documentation-unknown')
        self.assertEqual(r['gap']['documentation'],'documented-gap')
        self.assertEqual(r['overlap']['documentation'],'paper-coverage-only')
    def test_missing(self):
        self.assertEqual(evaluate((),())['geometry'],'geometry-unknown')
        self.assertEqual(evaluate(ALL,BOTH[:1])['geometry'],'geometry-unknown')
        self.assertEqual(evaluate((replace(ALL[0],covered=None),*ALL[1:]),BOTH)['documentation'],
                         'documentation-unknown')
    def test_mutations(self):
        for scopes,dims in ((ALL+ALL[:1],BOTH),(ALL,BOTH+BOTH[:1]),
            (ALL,(replace(BOTH[0],assembly='old'),)),(ALL,(replace(BOTH[0],unit='mm'),)),
            (ALL,(replace(BOTH[0],radius=-1),)),(ALL,(replace(BOTH[0],gauge='other'),)),
            ((replace(ALL[0],witness='other'),),BOTH)):
            with self.assertRaises(ValueError):
                evaluate(scopes,dims)
    def test_boundary(self):
        for key,val in report().items():
            if key!='synthetic':
                self.assertFalse(val['physical_work_authorized'])
                self.assertFalse(val['dynamic_test_observed'])

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
