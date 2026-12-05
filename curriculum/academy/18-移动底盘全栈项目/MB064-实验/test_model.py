from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import check,demo,load


def independent(size,local,p):
    a,b=map(F,local)
    x,y,k=p
    dirs=((1,0),(0,1),(-1,0),(0,-1))
    u,v=dirs[k]
    worldx,worldy=F(x)+u*a-v*b,F(y)+v*a+u*b
    return next(((i,j) for i,j in product(range(size[0]),range(size[1]))
                 if i<=worldx<i+1 and j<=worldy<j+1),None)


class Audit(TestCase):
    def test_ghost_wall(self):
        out=demo(load())
        self.assertEqual(out['wrong_columns'],4)
        self.assertEqual(len(out['naive_union']),8)
        self.assertEqual([r['state'] for r in out['candidate_reports']],['ambiguous_geometry']*4)

    def test_world_oracle(self):
        sz=(3,3)
        coords=(-1,0,F(1,2),F(3,2),3)
        offsets=list(product(coords,coords,range(4)))
        for a,b,p,p2 in product((F(-1,2),0,2),(-1,F(1,2),1),offsets[::4],offsets[1::5]):
            cc=[independent(sz,(a,b),q) for q in (p,p2)]
            out=check(sz,(a,b),[p,p2])
            self.assertEqual(out['candidate_cells'],sorted(set(x for x in cc if x is not None)))
            self.assertEqual(out['outside'],None in cc)
            expected='outside_possible' if None in cc else 'ambiguous_geometry' if cc[0]!=cc[1] else 'stable_geometry'
            self.assertEqual(out['state'],expected)

    def test_gates_and_bounds(self):
        sz=(6,4)
        local=(F(7,2),0)
        hypotheses=[(F(3,4),F(1,2),0),(F(5,4),F(1,2),0)]
        self.assertEqual(check(sz,local,hypotheses),dict(state='stable_geometry',candidate_cells=[(4,0)],outside=False))
        for key,expected in [('qualified','unverified_observation'),('aligned','unaligned'),('bounded','unknown_candidates')]:
            self.assertEqual(check(sz,local,hypotheses,**{key:False}),{'state':expected})
        self.assertEqual(check(sz,local,[]),{'state':'unknown_candidates'})
        out=check(sz,local,hypotheses+[(F(5,2),F(1,2),0)])
        self.assertEqual((out['state'],out['candidate_cells']),('outside_possible',[(4,0)]))
