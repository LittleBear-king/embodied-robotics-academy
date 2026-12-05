import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

X=(-1,-1,1,1)
U=(-1,1,-1,1)
Y=tuple(2*x for x in X)
W=tuple(x+u for x,u in zip(X,U))


def centered(x):
    a=sum(x,F(0))/len(x)
    return a,[v-a for v in x]


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def fit(w,y):
    m,a=centered(w)
    n,b=centered(y)
    d=dot(a,a)
    if not d:
        return [None,None,str(n),str(dot(b,b))]
    k=dot(a,b)/d
    c=n-k*m
    residual=[z-(c+k*v) for v,z in zip(w,y)]
    return [str(k),str(c),None,str(dot(residual,residual))]


def iv(z,w,y):
    _,z=centered(z)
    _,w=centered(w)
    _,y=centered(y)
    p,q=dot(z,y),dot(z,w)
    return [str(p),str(q),str(p/q) if q else None]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    out=ap.parse_args().out
    inputs=[X,W,tuple(x+3 for x in X),tuple(2*x for x in X),
            tuple(F(x,2) for x in X),tuple(-x for x in X),(6,)*4]
    repeat=[(x,F(2*x+u+v,2),x+u) for x,u,v in product((-1,1),repeat=3)]
    a,b,c=zip(*repeat)
    bump=[fit(b,tuple(2*x for x in a)),fit(c,tuple(2*x for x in a))]
    correction=[]
    for noise in (0,1,2,3):
        _,p=centered(W); _,q=centered(Y)
        var=dot(p,p)/len(W)
        cov=dot(p,q)/len(W)
        val=var-noise
        correction.append([str(val),str(cov/val) if val>0 else None])
    grid=[]
    for scale,dep,ind,intrude,zero in product(range(4),range(-2,3),range(4),(-1,0,1),(-3,0,2)):
        latent=tuple(scale*x for x in X)
        watch=tuple(t+dep*x+ind*u+zero for t,x,u in zip(latent,X,U))
        response=tuple(2*t+intrude*u for t,u in zip(latent,U))
        grid.append(fit(watch,response))
    out.mkdir()
    d=dict(model='paper-errors-in-variables-v1',fits=[fit(x,Y) for x in inputs],
           repeat=bump,correction=correction,
           iv=[iv(z,W,Y) for z in (X,W,tuple(x-u for x,u in zip(X,U)))],grid=grid)
    (out/'report.json').write_text(json.dumps(d,separators=(',',':'))+'\n', encoding='utf-8')


if __name__=='__main__':
    main()
