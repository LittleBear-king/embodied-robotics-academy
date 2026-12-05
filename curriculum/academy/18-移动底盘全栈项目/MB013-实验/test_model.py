import itertools
import unittest
from fractions import Fraction as Q
from model import scan

class Tests(unittest.TestCase):
    def test_manual(self):
        for s,y,status,values in (
            (0,0,'bounded',(Q(70,3),Q(70,3),Q(40,3),10,10,20,20)),
            (5,0,'bounded',(15,15,30,Q(15,2),Q(15,2),15,15)),
            (8,0,'bounded',(10,10,40,5,5,10,10)),
            (2,1,'bounded',(5,35,20,Q(5,2),10,Q(25,2),5)),
            (5,1,'support_boundary',None),
            (6,1,'nonphysical_support',None),
            (14,0,'support_boundary',None),
        ):
            self.assertEqual((status,values),scan(s,y,'1/2','1/2',10,10))
    def test_synth_reverse(self):
        # Generate admissible support cards first via the full normal simplex,
        # and use exact grid counting for allowed tangential pairs.
        n=0
        for nr,nl in itertools.product(range(1,18,2),repeat=2):
            nc=60-nr-nl
            if not 14<=nc<60:
                continue
            s=Q(6*nc-80,20)
            y=Q(2*(nl-nr),60)
            for cuts in ((4,8),(8,4),(4,4),(8,8)):
                valid=[
                  (i,j) for i,j in itertools.product(range(17),repeat=2)
                  if i<=cuts[0] and j<=cuts[1] and i<=nr and j<=nl
                ]
                pairs=max(i+j for i,j in valid)
                equal=max(i+j for i,j in valid if i==j)
                state,row=scan(s,y,Q(1,2),Q(1,2),Q(cuts[0],2),Q(cuts[1],2))
                self.assertEqual('bounded',state)
                self.assertEqual((nr,nl,nc),row[:3])
                self.assertEqual(Q(pairs,2),row[-2])
                self.assertEqual(Q(equal,2),row[-1])
                n+=1
        self.assertEqual(n,324)
    def test_null_not_zero(self):
        for slot in range(6):
            a=[5,0,Q(1,2),Q(1,2),10,10]
            a[slot]=None
            self.assertEqual(('uncovered',None),scan(*a))
        self.assertEqual(('uncovered',None),scan(2,0,1,1,2,2,False))
        self.assertEqual(('outside_scope',None),scan(15,0,1,1,2,2))
        self.assertEqual(('outside_scope',None),scan(1,0,-1,1,2,2))
        self.assertEqual((Q(15,2),0),scan(5,0,0,Q(1,2),10,10)[1][-2:])
    def test_near_break(self):
        left=scan(Q(19,10),0,Q(1,2),Q(1,2),10,10)[1]
        edge=scan(2,0,Q(1,2),Q(1,2),10,10)[1]
        right=scan(Q(21,10),0,Q(1,2),Q(1,2),10,10)[1]
        self.assertEqual((20,20,Q(119,6)),(left[-1],edge[-1],right[-1]))
