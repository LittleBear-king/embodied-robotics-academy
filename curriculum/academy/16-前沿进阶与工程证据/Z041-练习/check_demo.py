import argparse
from fractions import Fraction as F
from itertools import combinations,product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def oracle(xs,ys,ws):
    cross=[]
    for i,j in combinations(range(len(xs)),2):
        cross.append((ws[i]*ws[j],xs[j]-xs[i],ys[j]-ys[i]))
    q=sum(w*x*x for w,x,y in cross)
    center=F(sum(w*y for w,y in zip(ws,ys)),sum(ws))
    if q:
        k=F(sum(w*x*y for w,x,y in cross),q)
        ctr=F(sum(w*x for w,x in zip(ws,xs)),sum(ws))
        pred=[center+k*(x-ctr) for x in xs]
        coef=[str(center-k*ctr),str(k)]
        null=None
    else:
        coef=None; null=[str(-xs[0]),'1']
        pred=[center]*len(xs)
    r=[y-p for y,p in zip(ys,pred)]
    require(sum(w*e for w,e in zip(ws,r))==0 and
            sum(w*e*x for w,e,x in zip(ws,r,xs))==0,'weighted orthogonality')
    loss=sum(w*e*e for w,e in zip(ws,r))
    return dict(coeff=coef,pred=list(map(str,pred)),res=list(map(str,r)),
                dot=['0','0'],loss=str(loss),null=null)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('report',type=Path)
    d=json.loads(ap.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model cards holdout differences grid'.split()) and
            d['model']=='paper-normal-equations-v1','schema')
    a,b,c,e,far,g,shift,bad,empty,scaled=d['cards']
    require(a==dict(coeff=['2/3','2'],pred=['2/3','8/3','14/3'],
                    res=['1/3','-2/3','1/3'],dot=['0','0'],loss='2/3',null=None),'base hand')
    require(b==dict(coeff=None,pred=['2']*3,res=['-2','0','2'],dot=['0','0'],
                    loss='8',null=['-1','1']),'rank-deficient hand')
    require(c==dict(coeff=['1/3','2'],pred=['1/3','7/3','13/3'],
                    res=['2/3','-1/3','2/3'],dot=['0','0'],loss='4/3',null=None),'weighted hand')
    require(e==dict(a,coeff=['-34/3','2']) and
            far==dict(a,coeff=[str(F(2,3)-2*10**20),'2']),'center translation')
    require(g==dict(c,loss='4') and shift==dict(a,coeff=['11/3','2'],pred=['11/3','17/3','23/3']),
            'weight scaling and observation translation')
    require(bad is None and empty is None and scaled==dict(a,coeff=['2/3','4']),'invalid and scaling')
    require(d['holdout']==['20/3','7/3'],'independent left-out witness')
    exp=[str(sum((db+dk*x)**2 for x in (0,1,2))) for db,dk in product(range(-2,3),repeat=2)]
    require(d['differences']==exp,'parameter perturbation identity')
    grid=[oracle(x,y,w) for x in product(range(-1,2),repeat=3) for y in
          product(range(-1,2),repeat=3) for w in ((1,1,1),(1,2,4),(4,2,1))]
    require(d['grid']==grid,'independent pairwise centered fit')
    print(f'Z041 PASS: 10 hand cards, 1 holdout, {len(exp)} perturbations, {len(grid)} exact fits')


if __name__=='__main__':
    main()
