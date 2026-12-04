from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
import json

def need(ok):
    if not ok:
        raise ValueError('independent block arithmetic mismatch')

def expected(j,m):
    count=2**(j+j*m)
    vals={}
    for up in range(j+1):
        for vp in range(j*m+1):
            # Count each pair of positive-sign totals by binomial weights.
            z=F(2*(2*up-j),j)+F(3*(2*vp-j*m),j*m)
            vals[z]=vals.get(z,0)+comb(j,up)*comb(j*m,vp)
    return {'assignments':count,'support_points':len(vals),'mean':'0',
            'variance':str(F(4*m+9,j*m)),
            'tail_at_least_two':str(F(sum(w for v,w in vals.items() if abs(v)>=2),count))}

def budget(total,a,b):
    if total<5:
        return {'status':'infeasible'}
    # For fixed j and b>0, the allowed largest m has smallest variance.
    cand=[]
    for j in range(1,total//5+1):
        m=total//j-4
        cand.append((F(m*a*a+b*b,j*m),[j,m,j*(4+m)]))
    v=min(q for q,_ in cand)
    return {'status':'paper_minimum','variance':str(v),'plans':[p for q,p in cand if q==v]}

p=ArgumentParser(); p.add_argument('report',type=Path)
o=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
need(set(o)=={'scope','errors','budget','shared_block_errors'} and o['scope']=='synthetic-independent-blocks')
need(o['errors']=={f'{j},{m}':expected(j,m) for j,m in ((2,3),(3,2),(6,1))})
need(o['budget']=={f'{total},{a},{b}':budget(total,a,b)
                  for total,a,b in product((4,12,24),(0,2),(1,3))})
need(o['shared_block_errors']=={'j':2,'m':3,'correct_variance':'7/2',
                                'as_if_independent_rows':'13/6','all_repeats_reused':'13/2'})
print('3 exact finite-distribution cases / 12 independent budget cases passed')
