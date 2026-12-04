"""Finite paper repeated-case audit, not a physical worst-case bound."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

GROUPS=('flat','transition')
REPS=(1,2,3)
CELLS=tuple(product(GROUPS,REPS))
LIMIT=7
CAP=12

@dataclass(frozen=True)
class Trial:
    group: str
    rep: int
    severity: int
    session: str
    version: str='paper-protocol-v3'
    unit: str='paper-point-v1'

def make(values):
    return tuple(Trial(g,r,v,f'paper-{g}-{r}') for (g,r),v in zip(CELLS,values,strict=True))

A=make((4,5,6,4,5,6))
B=make((5,5,5,2,5,8))

def bounds(values,total,cap=CAP,limit=LIMIT):
    missing=total-len(values)
    count=sum(v>limit for v in values)
    lo=max(values,default=0)
    hi=cap if missing else lo
    return (lo,hi),(count,count+missing)

def audit(rows):
    actual={(r.group,r.rep):r for r in rows}
    if (len(actual)!=len(rows) or not actual.keys()<=set(CELLS)
        or any(type(r.rep) is not int or r.session!=f'paper-{r.group}-{r.rep}'
               or r.version!='paper-protocol-v3' or r.unit!='paper-point-v1'
               or type(r.severity) is not int or not 0<=r.severity<=CAP for r in rows)):
        raise ValueError('trial-binding')
    vals=[r.severity for r in rows]
    maxima,over=bounds(vals,len(CELLS))
    worst=max(vals) if vals else None
    return {'synthetic':True,'device_observed':False,
            'observed_mean':str(F(sum(vals),len(vals))) if vals else None,
            'observed_max':worst,'worst_cells':[k for k in CELLS if k in actual and actual[k].severity==worst],
            'planned_max_range':maxima,'over_limit_count_range':over,'denominator':len(CELLS),
            'unobserved':[k for k in CELLS if k not in actual],
            'block_range':{g:(max(xs)-min(xs) if len(xs)==len(REPS) else None)
                           for g in GROUPS for xs in ([r.severity for r in rows if r.group==g],)},
            'disposition':'observed-exceedance' if over[0] else 'coverage-unresolved' if over[1]
                          else 'paper-grid-within'}

def report():
    return {'plan_A':audit(A),'plan_B':audit(B),'blind_B':audit(B[:-1]),'no_rows':audit(())}

class Tests(unittest.TestCase):
    def test_equal_mean_unequal_tail(self):
        r=report()
        a,b=r['plan_A'],r['plan_B']
        self.assertEqual(a['observed_mean'],b['observed_mean'])
        self.assertEqual((a['observed_max'],b['observed_max']),(6,8))
        self.assertEqual(b['worst_cells'],[('transition',3)])
        self.assertEqual((b['block_range']['flat'],b['block_range']['transition']),(0,6))
    def test_missing(self):
        x=report()['blind_B']
        self.assertEqual(x['planned_max_range'],(5,12))
        self.assertEqual(x['over_limit_count_range'],(0,1))
        self.assertEqual(x['disposition'],'coverage-unresolved')
        self.assertIsNone(report()['no_rows']['observed_max'])
    def test_independent_grid(self):
        n=0
        for raw in product((None,0,1,2,3),repeat=3):
            observed=[a for a in raw if a is not None]
            complete=tuple(product(*(range(4) if z is None else (z,) for z in raw)))
            m=[max(q) for q in complete]
            h=[sum(x>1 for x in q) for q in complete]
            self.assertEqual(bounds(observed,3,3,1),((min(m),max(m)),(min(h),max(h))))
            n+=1
        self.assertEqual(n,125)
    def test_bad_binding(self):
        f=A[0]
        for rows in (A+A[:1],(replace(f,session='other'),),(replace(f,rep=9),),
                     (replace(f,version='old'),),(replace(f,unit='mm'),),(replace(f,severity=13),)):
            with self.assertRaises(ValueError):
                audit(rows)
    def test_permutation(self):
        self.assertEqual(audit(B),audit(B[::-1]))
    def test_scope(self):
        for v in report().values():
            self.assertFalse(v['device_observed'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
