from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def pack(xs): return [str(x) for x in xs]
def sub(a,b): return tuple(u-v for u,v in zip(a,b))
def dot(a,b): return sum(u*v for u,v in zip(a,b))
def scale(a,k): return tuple(k*u for u in a)
CASES={
'center':(6,5,0,0),'inside':(6,5,F(1,2),F(1,2)),
 'rim':(6,5,F(3,5),F(4,5)),'corner':(6,5,1,1),
 'zero':(5,5,0,0),'zero_bad':(5,5,F(1,2),0),'too_small':(4,5,0,0)}
def geom(R,r,x,y):
    R,r,x,y=map(F,(R,r,x,y))
    if min(R,r)<=0: raise ValueError('strict positive radii')
    c=R-r; t=x*x+y*y
    state='impossible' if c<0 else ('outside' if t>c*c else ('boundary' if t==c*c else 'inside'))
    return {'radial':str(c),'diameter_diff':str(2*c),'offset2':str(t),'kind':state,
            'unique_normal':state=='boundary' and c>0}
def dims():
    a=(F(29,5),F(6)); b=(F(24,5),F(5))
    c=(F(4),F(5)); d=(F(9,2),F(11,2))
    differ=lambda a,b:(a[0]-b[1],a[1]-b[0])
    E=differ(a,b); G=differ(c,d)
    beta=F(1,5)
    independent=differ((6-beta,6+beta),(5-beta,5+beta))
    return {'all':pack(E),'supports_one_for_all':E[0]>=1,'supports_one_for_some':E[1]>=1,
            'mixed':pack(G),'mixed_conditioned':pack((max(0,G[0]),G[1])),
            'shared':pack((1,1)),'unknown_relation_outer':pack(independent)}
def image():
    A=((2,0),(0,1)); B=((0,-1),(1,0))
    def mul(M,z): return tuple(dot(row,z) for row in M)
    w1=mul(A,(1,0)); w2=mul(B,(0,F(-1,2)))
    W=tuple(a+b for a,b in zip(w1,w2))
    return {'horizontal':'5/2','vertical':'3/2','horizontal_witness':[pack((1,0)),pack((0,F(-1,2)))],
            'horizontal_output':pack(W),'corner_joint':False,'identity_independent':'2',
            'identity_shared_opposite':'0','identity_shared_same':'2'}
def closure():
    c1,c2=F(1),F(1,2)
    rs=(F(0),F(3,2),F(8,5))
    return {str(r):{'exists':r<=c1+c2,'all_exact':r==0 and c1+c2==0,
                    'best':str(max(0,r-c1-c2)),'worst':str(r+c1+c2),
                    'shared_equals_exists':r==0} for r in rs}
def grids():
    label={'impossible':0,'outside':1,'boundary':2,'inside':3}
    vals=(F(1,2),F(1),F(2),F(3),F(4))
    xy=(F(-2),F(-1),F(-1,2),F(0),F(1,2),F(1),F(2))
    n=0; code=hashlib.sha256()
    for R,r,x,y in product(vals,vals,xy,xy):
        z=geom(R,r,x,y)
        c=R-r
        if c>=0:
            t=x*x+y*y
            if (t<=c*c)!=(z['kind'] in ('inside','boundary')): raise ValueError('consistency')
        code.update(bytes([label[z['kind']]])); n+=1
    return [n,code.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    u=(F(3,5),F(4,5)); lo=scale(u,-1)
    out={'schema':'Z066.paper.v1','scope':'synthetic-disk-only','cases':{k:geom(*p) for k,p in CASES.items()},
         'projection':{'dir':pack(u),'single':pack((-1,1)),
                       'pair':pack((-2,2)),'opposites':[pack(lo),pack(u)],
                       'difference':str(dot(u,sub(u,lo))),'same_state':'0','nonunit_one_side':'5'},
         'dimensions':dims(),'image':image(),'closure':closure(),
         'nonlinear':{'linear':'1/2','quadratic_remainder_bound':'1/8','endpoint':'5/8'},
         'grid':grids()}
    dst=Path(sys.argv[1]); dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
