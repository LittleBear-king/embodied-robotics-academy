import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def trace(t,r,y):
    error=[None if a is None or b is None else a-b for a,b in zip(r,y)]
    out=[]
    for i,e in enumerate(error):
        shown=None if e is None else str(e)
        if i==0:
            out.append([shown,'start',None])
            continue
        if None in (e,error[i-1],t[i],t[i-1]):
            out.append([shown,'unknown',None])
            continue
        h=F(t[i]-t[i-1])
        if h<=0:
            out.append([shown,'invalid_interval',None])
            continue
        rates=((e-error[i-1])/h,(r[i]-r[i-1])/h,(y[i]-y[i-1])/h)
        out.append([shown,'valid',list(map(str,(*rates,-rates[2])))])
    return out


def band(x,y,h):
    if x is None or y is None or h is None or any(v[0]>v[1] for v in (x,y,h)) or h[0]<=0:
        return None
    nums=y[0]-x[1],y[1]-x[0]
    pool=[F(i,j) for i,j in product(nums,h)]
    return list(map(str,(min(pool),max(pool))))


def wrap(delta):
    v=(delta+180)%360-180
    return None if v==-180 else int(v)


def filtered(d,h,tau):
    if tau<=0 or any(x is None for x in d) or min(h)<=0:
        return None
    z=F(0)
    out=[]
    for v,w in zip(d,h):
        z=(tau*z+w*v)/(tau+w)
        out.append(str(z))
    return out


def main():
    p=argparse.ArgumentParser(); p.add_argument('out',type=Path)
    out=p.parse_args().out
    t=(F(0),F(1,2),F(3,2),F(2))
    d=dict(model='paper-error-difference-v1',
           main=trace(t,(0,1,1,1),(0,0,F(1,4),F(1,2))),
           additional=[trace((0,1,1,2),(0,0,0,1),(0,None,0,1)),
                       trace((F(0),F(1),F(1)),(0,1,1),(0,0,1))],
           manual_bands=[band((0,F(1,4)),y,h) for y,h in
                         (((F(1,2),F(3,4)),(F(1,2),1)),((F(-1,2),F(-1,4)),(F(1,2),1)),
                          ((-1,1),(F(1,2),1)),((0,1),(0,1)))],
           manual_angle=[wrap(i) for i in (-358,358,180,-180,0)],
           manual_filter=[filtered((2,F(-1,4),F(-1,2)),(F(1,2),F(1),F(1,2)),F(1,2)),
                          filtered((2,None),(F(1),F(1)),F(1,2))],
           angle_grid=[wrap(i) for i in range(-721,722)],
           band_grid=[band(x,y,h) for x,y,h in product(
              tuple((a,b) for a in range(-2,3) for b in range(a,3)),
              tuple((a,b) for a in range(-2,3) for b in range(a,3)),
              ((F(1,4),F(1,2)),(F(1,2),F(1,2)),(1,2),(0,2)))],
           filter_grid=[filtered(r,h,t) for r,h,t in product(product((-2,-1,0,1,2),repeat=3),
                              ((F(1),)*3,(F(1,2),F(1),F(1,2))), (F(1,2),F(2)))])
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
