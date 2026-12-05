import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def oracle(z,p,r):
    if r is not None and r[1]<r[0]:
        return None
    anomaly='unknown' if None in (z,p) else 'quiet' if p-3<=z<=p+3 else 'flag'
    task=chain='unknown'
    if r is not None:
        a,b=r
        task='pass' if max(r)<=6 else 'fail' if min(r)>6 else 'unknown'
        if z is not None:
            u,v=z-1,z+1
            if u<=a and b<=v:
                chain='agree'
            elif max(u,a)>min(v,b):
                chain='conflict'
    return [anomaly,chain,task]


def verify(xs,d,record):
    a,b,m,q=map(F,record)
    require(a<=b and m==(a+b)/2,'reported interval order')
    def derivative(z):
        val=0
        for x in xs:
            if z>x+d:
                val+=d
            elif z<x-d:
                val-=d
            else:
                val+=z-x
        return val
    require(derivative(a)==derivative(b)==0,'stationarity endpoints')
    # Approach each boundary before crossing any different support knot.
    knots={x+t*d for x in xs for t in (-1,1)}
    eps_a=min([abs(k-a)/2 for k in knots if k!=a]+[F(1,7)])
    eps_b=min([abs(k-b)/2 for k in knots if k!=b]+[F(1,7)])
    require(derivative(a-eps_a)<0<derivative(b+eps_b),'all minimizers retained')
    signed=[abs(x-m) for x in xs]
    value=sum((t**2-max(0,t-d)**2)/2 for t in signed)
    require(value==q,'equivalent clipped loss')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model cases counts robust mean_median grid sweep'.split()) and
            d['model']=='paper-outlier-failure-v1','schema')
    U='unknown'
    require(d['cases']==[['flag','conflict','pass'],['flag','agree','fail'],['flag',U,U],
                          ['quiet','agree','fail'],['flag','conflict','fail'],['quiet','agree',U],
                          ['quiet',U,U],[U,U,'fail'],['quiet',U,U],None],'manual independent tickets')
    require(d['counts']==[1,4,4,1],'anti deletion denominator')
    require(d['mean_median']==['13/5','1'],'manual global estimators')
    require(d['robust']==[['5/4','5/4','5/4','59/8'],['1','5','3','5'],None,None],
            'manual robust point and plateau')
    grid=[oracle(*q) for q in product((None,0,4,6,9),(None,1,3,7),
                                       (None,)+tuple(product(range(5,9),repeat=2)))]
    require(d['grid']==grid,'independent inclusion and intersection')
    materials=list(product(product(range(-2,3),repeat=3),(F(1,2),F(1),F(2))))
    require(len(d['sweep'])==len(materials),'sweep coverage')
    for (x,r),record in zip(materials,d['sweep']):
        verify(x,r,record)
    print(f'Z047 PASS: 10 hand tickets, 4 loss cards, {len(grid)} interval cases, {len(materials)} convex checks')


if __name__=='__main__':
    main()
