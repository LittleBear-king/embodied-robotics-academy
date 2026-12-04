from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def bounds(trace,gamma=Q(1),lower=0,upper=3):
    l=u=Q(0)
    for i,x in enumerate(trace):
        a,b=(lower,upper) if x is None else (x,x)
        l+=a*gamma**i
        u+=b*gamma**i
    return [str(l),str(u)]

def contrast(aa,bb):
    a,b=map(Q,aa); c,d=map(Q,bb)
    return [str(a-d),str(b-c)]

def run():
    a=(2,1,None,None)
    b=(1,1,2,1)
    cases={'prefix':a,'complete':b,'internal_gap':(1,None,2,0),'verified_absorbing':(2,1,0,0)}
    plain={k:bounds(v) for k,v in cases.items()}
    discounted={k:bounds(v,Q(1,2)) for k,v in cases.items()}
    worlds=[3+i+j for i,j in product((-1,0,2),repeat=2)]
    grid=Counter('below' if v<5 else 'equal' if v==5 else 'above' for v in worlds)
    # Shared-input paper comparison: 2+z versus 1+z, z is a jointly constrained unknown.
    coupled=[2+z-(1+z) for z in (0,1,2,3)]
    return {'plain':plain,'discounted':discounted,
            'prefix_vs_complete':contrast(plain['prefix'],plain['complete']),
            'discounted_contrast':contrast(discounted['prefix'],discounted['complete']),
            'signed_worlds':{'count':len(worlds),'sum':sum(worlds),'support':sorted(set(worlds)),
                             'vs5':dict(grid)},
            'paired_shared_unknown':{'naive':contrast(('2','5'),('1','4')),
                                     'coupled':[min(coupled),max(coupled)]}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
