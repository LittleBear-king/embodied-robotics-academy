import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def fit(xs,ys,ws):
    if not xs or len(xs)!=len(ys) or len(xs)!=len(ws) or min(ws)<=0:
        return None
    n,sx,sy,sxx,sxy=(sum(w*z for w,z in zip(ws,col)) for col in (
        [1]*len(xs),xs,ys,[x*x for x in xs],[x*y for x,y in zip(xs,ys)]))
    det=n*sxx-sx*sx
    if det:
        b=F(sxx*sy-sx*sxy,det); k=F(n*sxy-sx*sy,det)
        values=[b+k*x for x in xs]
        coeff=[str(b),str(k)]
        null=None
    else:
        values=[F(sy,n)]*len(xs)
        coeff=None
        null=[str(-xs[0]),'1']
    residual=[y-p for y,p in zip(ys,values)]
    dot=[sum(w*r for w,r in zip(ws,residual)),
         sum(w*r*x for w,r,x in zip(ws,residual,xs))]
    return dict(coeff=coeff,pred=list(map(str,values)),res=list(map(str,residual)),
                dot=list(map(str,dot)),loss=str(sum(w*r*r for w,r in zip(ws,residual))),
                null=null)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('out',type=Path)
    out=ap.parse_args().out
    base=fit([0,1,2],[1,2,5],[1]*3)
    card=[
        base,
        fit([1]*3,[0,2,4],[1]*3),
        fit([0,1,2],[1,2,5],[1,4,1]),
        fit([6,7,8],[1,2,5],[1]*3),
        fit([10**20+i for i in range(3)],[1,2,5],[1]*3),
        fit([0,1,2],[1,2,5],[3,12,3]),
        fit([0,1,2],[4,5,8],[1]*3),
        fit([0,1,2],[1,2,5],[1,0,1]),
        fit([],[],[]),
        fit([F(0),F(1,2),F(1)], [1,2,5], [1]*3),
    ]
    trials=[]
    for db,dk in product(range(-2,3),repeat=2):
        b,k=map(F,base['coeff'])
        j=sum((y-(b+db+(k+dk)*x))**2 for x,y in zip([0,1,2],[1,2,5]))
        trials.append(str(j-F(base['loss'])))
    grid=[fit(x,y,w) for x in product(range(-1,2),repeat=3) for y in
          product(range(-1,2),repeat=3) for w in ((1,1,1),(1,2,4),(4,2,1))]
    p=F(base['coeff'][0])+3*F(base['coeff'][1])
    data=dict(model='paper-normal-equations-v1',cards=card,holdout=[str(p),str(9-p)],
              differences=trials,grid=grid)
    out.mkdir()
    (out/'report.json').write_text(json.dumps(data,separators=(',',':'))+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
