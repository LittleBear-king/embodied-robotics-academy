from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

T=(0,1,2,4,6)
A=(0,0,4,4)
B=(1,1,2,6)

def tail(x,t):
    return Q(sum(v>t for v in x),len(x))

def area(x,t=None):
    m=max(x) if t is None else t
    grid=sorted(set([0,m]+[v for v in x if 0<v<m]))
    return sum((b-a)*tail(x,a) for a,b in zip(grid,grid[1:]))

def worst_average(x,mass):
    left=mass
    total=Q()
    step=Q(1,len(x))
    for value in sorted(x,reverse=True):
        take=min(left,step)
        total+=value*take
        left-=take
    return total/mass

def fmt(xs):
    return list(map(str,xs))

def run():
    lo=(0,1,0,4)
    hi=(0,1,6,4)
    grid=list(product((0,2,4),repeat=3))
    return {'thresholds':list(T),'strict':[fmt(tail(x,t) for t in T) for x in (A,B)],
            'ge_at_4':fmt(Q(sum(v>=4 for v in x),len(x)) for x in (A,B)),
            'mean_area':fmt(area(x) for x in (A,B)),
            'cap3_area':fmt(area(x,3) for x in (A,B)),
            'excess3':fmt(area(x)-area(x,3) for x in (A,B)),
            'worst_mass_3_8':fmt(worst_average(x,Q(3,8)) for x in (A,B)),
            'missing':{'pointwise':[fmt(tail(x,t) for x in (lo,hi)) for t in T],
                       'mean':fmt(area(x) for x in (lo,hi))},
            'grid':{'size':len(grid),'area_sum':str(sum(area(x) for x in grid)),
                    'tail_sums':fmt(sum(tail(x,t) for x in grid) for t in (0,2,4))}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
