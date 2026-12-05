from fractions import Fraction as F
from itertools import product
from math import isqrt
from pathlib import Path
import json,sys
def add(u,v): return tuple(a+b for a,b in zip(u,v))
def rot(r,p):
    c,s=r; x,y=p
    return c*x-s*y,s*x+c*y
def apply(T,p):
    r,t=T
    return add(rot(r,p),t)
def compose(A,B):
    a,x=A; b,y=B
    return rot(a,b),apply(A,y)
def inverse(T):
    (c,s),p=T
    q=(c,-s)
    return q,rot(q,tuple(-x for x in p))
def pack(values): return [str(v) for v in values]
def roots(a,b,d):
    a,b,d=map(F,(a,b,d))
    if min(a,b)<=0 or d<0: raise ValueError('invalid triangle inputs')
    if d==0:
        return ['infinite' if a==b else 'none',None,None,[]]
    x=(d*d+a*a-b*b)/(2*d)
    h=a*a-x*x
    if h<0:
        return ['none',str(x),str(h),[]]
    n,q=isqrt(h.numerator),isqrt(h.denominator)
    ys=[]
    if n*n==h.numerator and q*q==h.denominator:
        v=F(n,q)
        ys=[v] if v==0 else [v,-v]
    return ['tangent' if h==0 else 'two',str(x),str(h),[pack((x,y)) for y in ys]]
def rank2(x,y,d):
    X=(2*x,2*y,0); Y=(2*(x-d),2*y,-2*(x-d))
    ds=[X[i]*Y[j]-X[j]*Y[i] for i,j in ((0,1),(0,2),(1,2))]
    return ds[0],2 if any(ds) else (1 if any(X+Y) else 0)
def trace_case():
    A=((0,1),(2,1))
    B=((F(3,5),F(4,5)),(3,0)); mate=(5,0)
    C=compose(A,B)
    y=apply(C,mate)
    right=((1,0),y)
    left=(C[0],y)
    return {'forward':pack(y),'inverse':pack(apply(inverse(C),y)),
            'rotation':pack(C[0]),'origin':pack(C[1]),
            'reverse_order':pack(apply(compose(B,A),mate)),
            'point_join':left[1]==right[1],'frame_join':left==right}
def tangents():
    out={}
    for y in (4,-4):
        x,d=F(3),F(6)
        u,v=F(1,2),-d/(4*y)
        res=(2*x*u+2*y*v,2*(x-d)*(u-1)+2*y*v)
        q=(x+u)**2+(y+v)**2-25
        r=(x+u-d-1)**2+(y+v)**2-25
        det,rank=rank2(x,F(y),d)
        out[str(y)]={'dxdy':pack((u,v)),'linear':pack(res),'finite':pack((q,r)),
                     'det':str(det),'full_rank':rank, 'dirs':[pack((x/5,F(y,5))),pack(((x-d)/5,F(y,5)))]}
    det,rank=rank2(5,0,10)
    return {'regular':out,'touch':{'det':str(det),'full_rank':rank,'given_dd_one':'inconsistent'},
            'coincident_side_rank':rank2(5,0,0)[1],
            'coincident_top_rank':rank2(0,5,0)[1]}
def grids():
    circle=0
    for a,b,d in product(range(1,9),range(1,9),range(17)):
        kind,x,h,p=roots(a,b,d)
        if d>0:
            if F(h)*4*d*d!=((a+b)**2-d*d)*(d*d-(a-b)**2):
                raise ValueError('factorization')
            for j,k in p:
                j,k=map(F,(j,k))
                if j*j+k*k!=a*a or (j-d)**2+k*k!=b*b: raise ValueError('witness')
        circle+=1
    transforms=0
    rs=((1,0),(0,1),(-1,0),(0,-1),(F(3,5),F(4,5)),(F(5,13),F(-12,13)))
    pts=((-2,1),(0,0),(4,-3))
    for ra,rb,pa,pb,w in product(rs,rs,pts,pts,pts):
        A,B=(ra,pa),(rb,pb)
        s=compose(A,B)
        if apply(s,w)!=apply(A,apply(B,w)) or apply(inverse(s),apply(s,w))!=w:
            raise ValueError('maps')
        transforms+=1
    return [circle,transforms]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    cases={'main':(5,5,6),'external':(5,5,10),'outside':(5,5,11),'unequal':(5,4,3),
           'internal':(5,3,2),'coincident':(5,5,0),'coincident_unequal':(5,4,0),'radical':(5,5,4)}
    out={'schema':'Z061.paper.v1','scope':'synthetic-plane-only',
         'frames':trace_case(),'circles':{k:roots(*v) for k,v in cases.items()},'tangent':tangents(),'grid':grids()}
    dst=Path(sys.argv[1]); dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
