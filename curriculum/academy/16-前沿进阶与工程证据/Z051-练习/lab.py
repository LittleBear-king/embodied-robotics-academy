import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def factor(k,h):
    a=1-k*h
    return [str(a),'decay' if abs(a)<1 else 'edge' if abs(a)==1 else 'growth']


def direct(x,k,widths):
    out=[str(x)]
    for h in widths:
        x=x*(1-k*h)
        out.append(str(x))
    return out


def delayed(x,z,a,n):
    out=[str(x)]
    for _ in range(n):
        z,x=x,x-a*z
        out.append(str(x))
    return out


def deadline(lo,hi,limit):
    if lo is None or hi is None:
        return 'unknown'
    if lo>hi:
        return 'invalid'
    return 'ontime' if hi<=limit else 'late' if lo>limit else 'unknown'


def trace(plan,act):
    return [list(map(str,(a-r for r,a in zip(plan,act)))),
            list(map(str,(b-a for a,b in zip(act,act[1:]))))]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    out=ap.parse_args().out
    half=F(1,2);quarter=F(1,4)
    common=[direct(F(1),2,[quarter]*4),direct(F(1),2,[half]*2)]
    held=[str(1-2*q) for q in (0,quarter,half)]
    freeze=(0,1,2,3)
    act=(F(0),F(9,8),F(2),F(25,8))
    slip=tuple(F(9*n,8) for n in freeze)
    gate=[deadline(*v,1) for v in ((F(7,8),1),(1,F(9,8)),(F(9,8),F(5,4)),
                                    (None,1),(2,1))]
    gs=[]
    for k,h,x,old,n in product(range(4),(quarter,half,F(3,4),F(1),F(5,4)),(-1,0,1),(-1,0,1),range(7)):
        gs.append([factor(k,h),direct(F(x),k,[h]*n)[-1],delayed(F(x),F(old),k*h,n)[-1]])
    dg=[deadline(a,b,t) for a,b,t in product((None,F(0),F(1,2),F(1),F(3,2)),
                                             (None,F(0),F(1,2),F(1),F(3,2)),
                                             (F(0),F(1,2),F(1)))]
    d=dict(model='paper-frozen-timing-v1',
           factors=[factor(2,h) for h in (quarter,half,F(3,4),F(1),F(5,4))],
           common=common,
           one_tick=delayed(F(1),F(1),F(1),6),
           substeps=[held,direct(F(1),2,[quarter]*2)],
           jitter=[direct(F(1),1,[half]*2),direct(F(1),1,[quarter,F(3,4)])],
           schedule=[trace(freeze,act),trace(freeze,slip)],
           gate=gate,loop_grid=gs,gate_grid=dg)
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
