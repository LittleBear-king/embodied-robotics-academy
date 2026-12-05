import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

A=(1,-1)*4
B=(1,1,-1,-1)*2
C=(1,)*8
ROOT=((1,0),(0,-1),(-1,0),(0,1))


def summarize(y,pred):
    if len(y)!=len(pred) or any(v is None for row in (y,pred) for v in row):
        return {'kind':'incomplete','power':None}
    r=tuple(a-b for a,b in zip(y,pred))
    n=len(r)
    if n!=4 and not(n==8 and r[:4]==r[4:]):
        return {'kind':'unsupported','power':None}
    P=[]
    for k in range(n):
        if n==8 and k%2:
            P.append(0)
            continue
        order=k if n==4 else k//2
        a=sum(value*ROOT[(i*order)%4][0] for i,value in enumerate(r[:4]))*(n//4)
        b=sum(value*ROOT[(i*order)%4][1] for i,value in enumerate(r[:4]))*(n//4)
        P.append(a*a+b*b)
    ACF=[sum(v*r[(i+j)%n] for i,v in enumerate(r)) for j in range(n)]
    ss=sum(x*x for x in r)
    return dict(kind='complete',power=P,one=[P[0],*[2*x for x in P[1:n//2]],P[n//2]],
                acf=ACF,r=list(r),mean=str(F(sum(r),n)),sse=ss,mse=str(F(ss,n)))


def cross(u,r):
    return [sum(v*r[(i+j)%len(r)] for i,v in enumerate(u)) for j in range(len(r))]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    out=p.parse_args().out
    Bshift=B[-1:]+B[:-1]
    # Paper responses include a baseline response of two.
    cases=[summarize(tuple(x+2 for x in seq),(2,)*len(seq))
           for seq in (A,B,C,Bshift,(0,)*8,(1,0,-1,0))]
    cases+=[summarize((0,0,0,None,0,0,0,0),(0,)*8),
            summarize((1,0,0,0,0,0,0,0),(0,)*8)]
    d=dict(model='paper-holdout-spectrum-v1',train=['paper-fit'],
           held=['paper-A','paper-B','paper-C','paper-C-removed-mean','paper-window-checks'],
           cases=cases, demean=['1',cases[2]['sse']-cases[4]['sse']],
           cross=[cross(A,A),cross(A,B),cross((1,0,0,0),(0,1,0,0))],
           grid=[summarize(r,(0,)*4) for r in product(range(-2,3),repeat=4)])
    out.mkdir()
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
