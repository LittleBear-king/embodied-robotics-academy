import argparse
from fractions import Fraction as F
from itertools import combinations,product
import json
from pathlib import Path

Q=(0,2,4,6)


def bounds(rows):
    if any(l>h for _,l,h in rows):
        return {'kind':'invalid'}
    if not rows:
        return {'kind':'no_obs'}
    rows=sorted(rows)
    lo=hi=None
    for (x,l,h),(y,a,b) in combinations(rows,2):
        if x==y:
            if max(l,a)>min(h,b):
                return {'kind':'empty'}
        else:
            c,d=F(a-h,y-x),F(b-l,y-x)
            lo=c if lo is None else max(c,lo)
            hi=d if hi is None else min(d,hi)
    if lo is None:
        x=rows[0][0]
        at=list(map(str,(max(y[1] for y in rows),min(y[2] for y in rows))))
        return dict(kind='unbounded',k=[None,None],b=at if x==0 else [None,None],
                    q=[at if x==v else [None,None] for v in Q])
    if lo>hi:
        return {'kind':'empty'}
    knots={lo,hi}
    for (x,l,h),(y,a,b) in combinations(rows,2):
        if x!=y:
            for c in (F(a-l,y-x),F(b-h,y-x)):
                if lo<=c<=hi:
                    knots.add(c)
    vals=[]
    for k in knots:
        lower=max(l-x*k for x,l,h in rows)
        upper=min(h-x*k for x,l,h in rows)
        vals.append((k,lower,upper))
    out=[[str(min(z+q*k for k,z,w in vals)),str(max(w+q*k for k,z,w in vals))]
         for q in Q]
    return dict(kind='bounded',k=list(map(str,(lo,hi))),b=out[0],q=out)


def decide(row,i,t):
    if row['kind'] in ('no_obs','empty','invalid'):
        return 'not_applicable'
    lo,hi=row['q'][i]
    return 'all' if hi is not None and F(hi)<=t else 'none' if lo is not None and F(lo)>t else 'unknown'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    base=((0,1,2),(2,5,6),(4,8,10))
    cases=[base,((0,2,2),*base[1:]),((0,2,2),(2,5,6),(4,8,8)),
           ((2,5,6),(2,6,7)),((2,5,6),(2,7,8)),((0,3,1),),(),
           (*base,(6,8,9)),((0,-2,1),(0,0,1))]
    fitted=[bounds(z) for z in cases]
    grid=[]
    for pos,lows,widths in product(((-2,0,3),(0,0,2),(1,1,1),(0,1,4)),
                                    product(range(-1,2),repeat=3),product((0,1,2),repeat=3)):
        grid.append(bounds([(x,v,v+w) for x,v,w in zip(pos,lows,widths)]))
    out.mkdir()
    data=dict(model='paper-parameter-bands-v1',queries=list(Q),cards=fitted,
              loose=[['7','11'],['10','31/2']],
              gate=[decide(fitted[0],3,t) for t in (10,14,15,F(59,4))]+
                   [decide(fitted[3],i,6) for i in (0,1)]+[decide(fitted[4],0,10)],
              grid=grid)
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
