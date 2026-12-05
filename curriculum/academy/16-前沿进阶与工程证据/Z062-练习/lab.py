from fractions import Fraction as F
from itertools import product
from math import isqrt
from pathlib import Path
import hashlib,json,sys
CASES={
'main':(9,3,5,5,1,0),'opposite':(9,3,5,5,-1,0),
'external':(9,3,5,7,-1,0),'internal':(9,3,8,2,1,0),
'coincident':(3,3,5,5,1,0),'coincident_unequal':(3,3,5,4,1,0),
'oblique':(6,5,F(25,8),F(25,8),F(3,5),F(4,5)),
'mirror':(6,5,F(25,8),F(25,8),F(3,5),F(-4,5)),
'middle':(9,3,5,5,0,1),'radical':(9,3,4,4,1,0),'nested':(9,3,9,2,1,0)}
def cross(U,V): return U[0]*V[1]-U[1]*V[0]
def sub(U,V): return U[0]-V[0],U[1]-V[1]
def mag2(U): return U[0]**2+U[1]**2
def sign(x): return (x>0)-(x<0)
def proper(P,Q,U,V):
    return cross(sub(Q,P),sub(U,P))*cross(sub(Q,P),sub(V,P))<0 and cross(sub(V,U),sub(P,U))*cross(sub(V,U),sub(Q,U))<0
def pack(P): return [str(x) for x in P]
def fold(g,r,s,t,c,w):
    g,r,s,t,c,w=map(F,(g,r,s,t,c,w))
    if min(g,r,s,t)<=0 or c*c+w*w!=1:
        raise ValueError('invalid paper lengths or direction')
    A=(0,0); B=(r*c,r*w); D=(g,0)
    E=sub(D,B); N=(-E[1],E[0]); R2=mag2(E)
    out={'B':pack(B),'D':pack(D),'R2':str(R2),'k':None,'ell2':None,'solutions':[]}
    if not R2:
        return {**out,'kind':'coincident' if s==t else 'none'}
    k=(R2+s*s-t*t)/(2*R2); J=s*s/R2-k*k
    out.update(k=str(k),ell2=str(J),kind='two' if J>0 else ('tangent' if J==0 else 'none'))
    if J>=0:
        u,v=isqrt(J.numerator),isqrt(J.denominator)
        if u*u==J.numerator and v*v==J.denominator:
            off=F(u,v)
            for e in ([off,-off] if off else [off]):
                C=tuple(p+k*d+e*n for p,d,n in zip(B,E,N))
                bc,dc=sub(C,B),sub(C,D)
                if mag2(bc)!=s*s or mag2(dc)!=t*t: raise ValueError('bad loop')
                area=cross(E,bc)
                out['solutions'].append(dict(C=pack(C),side=sign(area),block_det=str(4*cross(bc,dc)),
                      proper_crossing=proper(A,B,C,D) or proper(B,C,D,A)))
    return out
def angular():
    result={}
    for c in (F(-1,5),F(-5,27),F(0),F(1)):
        d=90-54*c
        result[str(c)]={'R2':str(d),'kind':'none' if d>100 else ('tangent' if d==100 else 'two')}
    return {'cos_min':'-5/27','cards':result,'range_R2':['36','144']}
def grids():
    count=valid=0
    statuses={'none':0,'tangent':1,'two':2,'coincident':3}
    seq=hashlib.sha256()
    for g,r,s,t,(c,w) in product(range(1,7),range(1,7),range(1,7),range(1,7),
          ((1,0),(-1,0),(0,1),(0,-1),(F(3,5),F(4,5)),(F(3,5),F(-4,5)),
           (F(-3,5),F(4,5)),(F(-3,5),F(-4,5)))):
        v=fold(g,r,s,t,c,w)
        z=F(v['R2'])
        if z:
            j=F(v['ell2'])
            if 4*z*z*j!=((s+t)**2-z)*(z-(s-t)**2): raise ValueError('area factor')
        seq.update(bytes([statuses[v['kind']]]))
        count+=1
        valid+=v['kind']!='none'
    return [count,valid,seq.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    invalid=0
    for p in ((0,3,5,5,1,0),(9,3,5,-1,1,0),(9,3,5,5,1,1)):
        try: fold(*p)
        except ValueError: invalid+=1
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z062.paper.v1','scope':'synthetic-plane-only','cases':{k:fold(*v) for k,v in CASES.items()},
         'angular':angular(),'invalid':invalid,'grid':grids(),
         'fixed_input_jump':{'ordered_sides':[1,-1],'distance_squared':'64','continuity':'not-supported'}}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
