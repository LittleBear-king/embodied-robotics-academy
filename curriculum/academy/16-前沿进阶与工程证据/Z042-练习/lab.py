import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def prep(xs):
    if not xs:
        return None
    c=sum(xs,F(0))/len(xs)
    d=max(abs(x-c) for x in xs)
    return (c,d) if d else None


def calc(xs,ys):
    obj=prep(xs)
    if obj is None:
        return None
    c,s=obj
    z=[(x-c)/s for x in xs]
    n=len(z)
    a=sum(ys,F(0))/n
    beta=sum(k*y for k,y in zip(z,ys))/sum(k*k for k in z)
    k=beta/s
    b=a-k*c
    pred=[a+beta*t for t in z]
    return {'stat':list(map(str,obj)),'z':list(map(str,z)),
            'norm':list(map(str,(a,beta))),'raw':list(map(str,(b,k))),
            'pred':list(map(str,pred))}


def transform(values,learnt):
    return [(v-learnt[0])/learnt[1] for v in values]


def ridge(xs,ys,pen):
    return sum(x*y for x,y in zip(xs,ys))/(sum(x*x for x in xs)+pen)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    xs=(1000,1002,1004); ys=(1,2,5)
    base=calc(xs,ys)
    c,s=map(F,base['stat'])
    a,be=map(F,base['norm'])
    q1=(1006,1008); q2=(998,1014)
    v1=transform(q1,(c,s));v2=transform(q2,(c,s))
    leak=prep(xs+q1[:1])
    ridge_raw=ridge((-2,0,2),(-2,0,2),F(1))
    ridge_different=ridge((-1,0,1),(-2,0,2),F(1))/2
    ridge_same=ridge((-1,0,1),(-2,0,2),F(1,4))/2
    grid=[]
    for x,y,offset,factor in product(product((-1,0,1),repeat=3),product((-1,0,1),repeat=3),
                                      (0,10**20),(F(1,10**10),F(7,2))):
        grid.append(calc(tuple(offset+factor*z for z in x),y))
    data=dict(model='paper-training-scale-v1',training_ids=['paper-a','paper-b','paper-c'],
              base=base,
              held=[[list(map(str,v)),[str(a+be*z) for z in v]] for v in (v1,v2)],
              holdout_error=str(9-(a+be*v1[0])),hypothetical_leak=list(map(str,leak)),
              ridge=list(map(str,(ridge_raw,ridge_different,ridge_same))),
              degenerate=[calc((),()),calc((9,9,9),(0,1,2))],grid=grid)
    out.mkdir()
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
