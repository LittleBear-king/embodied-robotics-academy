import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def diagnose(z,p,r):
    if r is not None and r[0]>r[1]:
        return None
    tag='unknown' if z is None or p is None else 'flag' if abs(z-p)>3 else 'quiet'
    e=f='unknown'
    if r is not None:
        lo,hi=r
        f='pass' if hi<=6 else 'fail' if lo>6 else 'unknown'
        if z is not None:
            near=0 if lo<=z<=hi else min(abs(lo-z),abs(hi-z))
            far=max(abs(lo-z),abs(hi-z))
            e='agree' if far<=1 else 'conflict' if near>1 else 'unknown'
    return [tag,e,f]


def robust(xs,d):
    if not xs or d<=0:
        return None
    def slope(z):
        return sum(min(d,max(-d,z-x)) for x in xs)
    cut=sorted(set(x+a*d for x in xs for a in (-1,1)))
    roots=[x for x in cut if slope(x)==0]
    for x,y in zip(cut,cut[1:]):
        l,r=slope(x),slope(y)
        if l<0<r:
            roots.append(x+F(-l,r-l)*(y-x))
    a,b=min(roots),max(roots)
    mid=(a+b)/2
    loss=sum((mid-x)**2/2 if abs(mid-x)<=d else d*(abs(mid-x)-d/2) for x in xs)
    return list(map(str,(a,b,mid,loss)))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    rows=[(9,1,(1,1)),(9,1,(9,9)),(9,1,None),(7,7,(7,7)),
          (9,1,(7,7)),(6,3,(6,7)),(5,3,(6,7)),
          (None,1,(8,8)),(1,1,None),(1,1,(7,6))]
    tabs=[diagnose(*r) for r in rows]
    f=[v[2] for v in tabs if v is not None]
    rr=((1,1,1,1,9),(0,6),(),(0,0))
    rd=(F(1),F(1),F(1),F(0))
    cases=[robust(x,d) for x,d in zip(rr,rd)]
    grid=[diagnose(*q) for q in product((None,0,4,6,9),(None,1,3,7),
                                        (None,)+tuple(product(range(5,9),repeat=2)))]
    sweep=[robust(x,d) for x,d in product(product(range(-2,3),repeat=3),(F(1,2),F(1),F(2)))]
    out.mkdir()
    d=dict(model='paper-outlier-failure-v1',cases=tabs,counts=[f.count(x) for x in ('pass','fail','unknown')]+[tabs.count(None)],
           robust=cases,mean_median=['13/5','1'],grid=grid,sweep=sweep)
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
