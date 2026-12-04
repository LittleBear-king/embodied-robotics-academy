"""Synthetic parameter-domain test, never controls devices or loads real data."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
import json
import random

RANGE=range(1,5)
SEED=781
CARDS=[(4,4,1),(4,1,2),(1,4,2),(4,1,1),(3,2,1),(1,1,1)]
def reason(a,b,t):
    result=[]
    if a+b>5: result.append('workspace_joint')
    if max(a,b)>2*t: result.append('component_rate')
    return result

def check_params(values):
    if set(values)!={'a','b','ticks'}: raise ValueError('unapproved parameter')
    vals=tuple(values[k] for k in ('a','b','ticks'))
    if any(type(v) is not int or v not in RANGE for v in vals): raise ValueError('outside scope')
    return vals

def trace(q):
    a,b,n=q
    if reason(*q): return None
    return [[str(Fraction(a*k,n)),str(Fraction(b*k,n))] for k in range(n+1)]

def run():
    accepted=[]; rejected=[]; counts=Counter()
    for q in product(RANGE,repeat=3):
        why=reason(*q)
        counts['+'.join(why) or 'valid']+=1
        (rejected if why else accepted).append(dict(q=q,reason=why,trace=trace(q)))
    draws=[]
    rng=random.Random(SEED)
    for index in range(32):
        x=rng.randrange(len(accepted))
        draws.append(dict(index=index,pool_index=x,q=accepted[x]['q']))
    return dict(lesson='BF078',synthetic=True,contract=dict(seed=SEED,randomizable=['a','b','ticks'],
                     fixed=['neutral_zero','axis_identity','common_clock','linear_shape'],
                     unknown=['real_material','physical_collision','real_delay'],
                     domain=[1,4],joint_budget=5,component_step_bound=2),
                counts=counts,accepted=accepted,rejected=rejected,draws=draws,
                coverage=dict(draws=len(draws),unique=len({d['q'] for d in draws}),feasible=len(accepted)),
                extremes=[dict(q=q,reason=reason(*q),trace=trace(q)) for q in CARDS])

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    s=json.dumps(run(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
