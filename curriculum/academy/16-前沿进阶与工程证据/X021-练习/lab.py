from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def mean(v):
    return Q(sum(v),len(v))

def var(v):
    center=mean(v)
    return mean([(x-center)**2 for x in v])

def fmt(seq):
    return [str(q) for q in seq]

def decompose(groups,weights):
    centers=[mean(row) for row in groups]
    center=sum(w*m for w,m in zip(weights,centers))
    within=sum(w*var(row) for w,row in zip(weights,groups))
    between=sum(w*(m-center)**2 for w,m in zip(weights,centers))
    full=sum(w*mean([(x-center)**2 for x in row]) for w,row in zip(weights,groups))
    return fmt((center,within,between,full))

def run():
    groups=((0,2),(2,4,4,6))
    worlds=[]
    for (a,b),(p,q,r,s) in product(product((-2,2),repeat=2),product((-1,1),repeat=4)):
        worlds.append((a+p,a+q,b+r,b+s))
    averages=[mean(row) for row in worlds]
    cov_same=mean([x*y for x,y,z,w in worlds])
    cov_between=mean([x*z for x,y,z,w in worlds])
    return {'case':{'pooled_rows':decompose(groups,(Q(1,3),Q(2,3))),
                    'equal_groups':decompose(groups,(Q(1,2),Q(1,2)))},
            'grid':{'size':len(worlds),'mean':str(mean(averages)),
                    'mean_variance':str(var(averages)),
                    'row_variance':str(var([row[0] for row in worlds])),
                    'covariance':fmt([cov_same,cov_between]),
                    'mean_square_sum':str(sum(q*q for q in averages)),
                    'independence_naive':str(var([row[0] for row in worlds])/4)}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
