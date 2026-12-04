"""Paper resource accounting only: no device, billing or training access."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product

@dataclass(frozen=True)
class Attempt:
    name: str
    start: int
    end: int
    devices: tuple
    outcome: str
    data: str = 'paper-data-v2'
    target: str = 'paper-target-v3'
    clock: str = 'paper-min-v1'

@dataclass(frozen=True)
class Sample:
    attempt: str
    device: str
    start: int
    end: int

A=(Attempt('A0',0,4,('G0',),'failed'),Attempt('A1',4,10,('G0','G1'),'target'))
B=(Attempt('B0',0,12,('G0',),'target'),)
OBS=(Sample('A0','G0',0,2),Sample('A1','G0',4,8),Sample('A1','G0',7,9),
     Sample('A1','G1',5,8))

def union_length(spans):
    result=0
    right=None
    for a,b in sorted(spans):
        if right is None or a>=right:
            result+=b-a
            right=b
        elif b>right:
            result+=b-right
            right=b
    return result

def calc(rows,samples=()):
    if not rows:
        raise ValueError('empty-plan')
    by={r.name:r for r in rows}
    if len(by)!=len(rows):
        raise ValueError('duplicate')
    reservations={}
    for r in rows:
        if (type(r.start) is not int or type(r.end) is not int or not 0<=r.start<r.end
            or not r.devices or len(set(r.devices))!=len(r.devices)
            or not set(r.devices)<={'G0','G1'}
            or (r.data,r.target,r.clock)!=('paper-data-v2','paper-target-v3','paper-min-v1')
            or r.outcome not in ('target','failed','unknown')):
            raise ValueError('attempt')
        for g in r.devices:
            reservations.setdefault(g,[]).append((r.start,r.end))
    total = sum((r.end-r.start)*len(r.devices) for r in rows)
    if sum(map(union_length,reservations.values()))!=total:
        raise ValueError('overlapping-reservation')
    active={}
    for x in samples:
        r=by.get(x.attempt)
        if (r is None or x.device not in r.devices or type(x.start) is not int
            or type(x.end) is not int or not r.start<=x.start<x.end<=r.end):
            raise ValueError('sample-binding')
        active.setdefault((x.attempt,x.device),[]).append((x.start,x.end))
    observed=sum(map(union_length,active.values()))
    ok=sum(r.outcome=='target' for r in rows)
    uncertain=sum(r.outcome=='unknown' for r in rows)
    return {'wall_window_min':max(r.end for r in rows)-min(r.start for r in rows),
            'g_min':total,'g_min_failed':sum((r.end-r.start)*len(r.devices) for r in rows if r.outcome=='failed'),
            'observed_active_g_min_lower':observed if samples else None,
            'target_count_bounds':[ok,ok+uncertain],
            'g_min_per_confirmed_target':str(Fraction(total,ok)) if ok else None,
            'g_min_per_eventual_target_bound_if_positive':
                [str(Fraction(total,ok+uncertain)),str(Fraction(total,max(1,ok)))] if ok+uncertain else None,
            'charge_observed':False,'physical_gpu_observed':False}

def report():
    return {'synthetic':True,'plan_a':calc(A,OBS),'plan_b':calc(B),
            'unknown-a':calc((A[0],replace(A[1],outcome='unknown')),OBS)}

class Tests(unittest.TestCase):
    def test_wall_and_g(self):
        r=report()
        self.assertEqual((r['plan_a']['wall_window_min'],r['plan_a']['g_min']),(10,16))
        self.assertEqual((r['plan_b']['wall_window_min'],r['plan_b']['g_min']),(12,12))
        self.assertEqual(r['plan_a']['g_min_failed'],4)
    def test_union_and_missing(self):
        a,b=report()['plan_a'],report()['plan_b']
        self.assertEqual(a['observed_active_g_min_lower'],10)
        self.assertIsNone(b['observed_active_g_min_lower'])
    def test_independent_grid(self):
        intervals=tuple((a,b) for a in range(5) for b in range(a+1,6))
        for x,y in product(intervals,repeat=2):
            occupied=set(range(*x))|set(range(*y))
            self.assertEqual(union_length((x,y)),len(occupied))
        self.assertEqual(len(intervals)**2,225)
    def test_unknown(self):
        x=report()['unknown-a']
        self.assertEqual(x['target_count_bounds'],[0,1])
        self.assertIsNone(x['g_min_per_confirmed_target'])
        self.assertEqual(x['g_min_per_eventual_target_bound_if_positive'],['16','16'])
    def test_invalid(self):
        for rows,obs in ((A,OBS+(Sample('A1','G0',3,5),)),
                         ((A[0],replace(A[1],start=3)),()),
                         ((replace(B[0],data='older'),),()),
                         ((replace(B[0],clock='s'),),()),
                         (B,(Sample('B0','G1',0,1),)),(A+A[:1],())):
            with self.assertRaises(ValueError):
                calc(rows,obs)
    def test_boundary(self):
        self.assertFalse(report()['plan_a']['charge_observed'])
        self.assertFalse(report()['plan_a']['physical_gpu_observed'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
