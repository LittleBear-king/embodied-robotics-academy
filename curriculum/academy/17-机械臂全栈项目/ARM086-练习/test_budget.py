from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from unittest import TestCase
from paper_budget import LEVELS, Row, assess, paired_delta

PLAN = tuple('r'+str(i) for i in range(20))
OFF = tuple(Row(k,i*10,i*10+x,'disabled')
            for i,(k,x) in enumerate(zip(PLAN,[10]*18+[20,30])))
ON = tuple(Row(k,i*10,i*10+x,'missing' if i in (3,19) else 'recorded')
            for i,(k,x) in enumerate(zip(PLAN,[10]*18+[45,80])))

def independent_order(xs,p):
    # Empirical generalized inverse of the cumulative count, not direct rank indexing.
    return min(x for x in set(xs) if 100*sum(y<=x for y in xs)>=len(xs)*p)

def world_bounds(items,cap,deadline=1):
    unknown=items.count(None)
    partial=[]
    for fill in product(range(cap+1),repeat=unknown):
        source=iter(fill)
        complete=[next(source) if x is None else x for x in items]
        partial.append(tuple(independent_order(complete,p) for p in LEVELS)
                       +(sum(x>deadline for x in complete),))
    return tuple((min(vals),max(vals)) for vals in zip(*partial))

class BudgetTest(TestCase):
    def test_baseline_pair_and_lost_detail(self):
        off=assess(PLAN,OFF,False)
        on=assess(PLAN,ON,True)
        self.assertEqual((off.mean_seen,off.quantiles_seen,off.deadline_misses),
                         (Q(23,2),(10,20,30,30),(0,0)))
        self.assertEqual((on.mean_seen,on.quantiles_seen,on.deadline_misses),
                         (Q(61,4),(10,45,80,80),(2,2)))
        self.assertEqual((on.seen,on.recorded,on.missing_detail),(20,18,2))
        self.assertEqual(paired_delta(OFF,ON),(20,Q(15,4),50))
        partial=ON[:-1]+(replace(ON[-1],finished=None),)
        r=assess(PLAN,partial,True)
        self.assertEqual(r.quantiles_seen,(10,45,45,45))
        self.assertEqual(r.quantile_bounds,((10,10),(10,45),(45,None),(45,None)))
        self.assertEqual(r.deadline_misses,(1,2))
        self.assertEqual(paired_delta(OFF,partial),(19,Q(25,19),25))

    def test_explicit_rows_validation(self):
        for invalid in (ON[:-1],ON[:-1]+(ON[0],),
                        (replace(ON[0],finished=-1),)+ON[1:],
                        (replace(ON[0],detail='disabled'),)+ON[1:]):
            with self.assertRaises(ValueError): assess(PLAN,invalid,True)
        with self.assertRaises(ValueError): paired_delta(OFF,(replace(ON[0],release=9),)+ON[1:])
        self.assertEqual(assess((),(),False).quantile_bounds,((None,None),)*4)

    def test_independent_finite_worlds(self):
        keys=('a','b','c','d')
        checked=0
        for xs in product((None,0,1,3),repeat=4):
            rows=[Row(k,0,x,'disabled') for k,x in zip(keys,xs)]
            first=world_bounds(xs,3)
            larger=world_bounds(xs,7)
            expected=tuple((a[0],a[1] if a[1]==b[1] else None)
                           for a,b in zip(first[:-1],larger[:-1]))
            out=assess(keys,rows,False,1)
            self.assertEqual(out.quantile_bounds,expected,xs)
            self.assertEqual(out.deadline_misses,larger[-1],xs)
            checked+=1
        self.assertEqual(checked,256)
