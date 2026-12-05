import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

E=(F(0),F(1,10**4),F(1,10),F(1),F(2))
H=(F(-1,20),F(0),F(1,20))
A=(1,-1,1,-1)
Q=(1,1,-1,-1)
R=(1,-1,-1,1)


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def data(e,eta=0,add=False):
    rows=[(a,a+e*q,a+2*(a+e*q)+r+eta*q) for a,q,r in zip(A,Q,R)]
    if add:
        rows.append((1,-1,-1))
    return rows


def sq(rows,x,y):
    return sum((u-a*x-b*y)**2 for a,b,u in rows)


def gram(rows):
    aa=sum(a*a for a,b,r in rows)
    ab=sum(a*b for a,b,r in rows)
    bb=sum(b*b for a,b,r in rows)
    return aa,ab,bb


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model base added rank cost profile response'.split()) and
            d['model']=='paper-valley-v1','schema')
    require(d['base']==['4','1/25','401/25','-1','1'] and
            d['added']==['101/25','401/25'],'hand compensation and holdout')
    ranks=[]
    for e in E:
        a,b,c=gram(data(e)); det=a*c-b*b
        ranks.append([2 if det else 1,str(det)])
    require(d['rank']==ranks and gram(data(0,add=True))==(5,3,5),'independent gram')
    costs=[]
    for e,x,y,add in product(E,range(-4,5),range(-4,5),(False,True)):
        v=data(e,add=add)
        costs.append(str(sq(v,1+x,2+y)-sq(v,1,2)))
    require(d['cost']==costs,'independent residual difference')
    prof=[]
    for e,t in product(E,range(-4,5)):
        v=data(e); center=sq(v,1,2)
        aa,ab,bb=gram(v)
        # Recover the conditional optima from row-wise gradient dot products.
        shifted_1=1+sum(a*(u-a-b*(2+t)) for a,b,u in v)/aa
        shifted_2=2+sum(b*(u-a*(1+t)-2*b) for a,b,u in v)/bb
        prof.append(list(map(str,(sq(v,1,2+t)-center,sq(v,shifted_1,2+t)-center,
                                  shifted_2-2,sq(v,1+t,shifted_2)-center))))
    require(d['profile']==prof,'independent profiled row derivative')
    responses=[]
    for e,h in product(E,H):
        v=data(e,h)
        aa,ab,bb=gram(v)
        uy=sum(a*y for a,b,y in v); vy=sum(b*y for a,b,y in v)
        det=aa*bb-ab*ab
        if det:
            x=(bb*uy-ab*vy)/det
            y=(aa*vy-ab*uy)/det
            responses.append([[str(x),str(y)],str(x-y),str(sq(v,x,y))])
        else:
            a=F(uy,aa)
            responses.append([None,str(a),str(sq(v,a,0))])
    require(d['response']==responses,'independent normal-system perturbation')
    print(f'Z043 PASS: hand contrasts, {len(ranks)} ranks, {len(costs)} residual costs, '
          f'{len(prof)} profiles, {len(responses)} observation changes')


if __name__=='__main__':
    main()
