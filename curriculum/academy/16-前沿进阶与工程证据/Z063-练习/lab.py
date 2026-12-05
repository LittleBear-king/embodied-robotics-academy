from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def dot(u,v): return sum(x*y for x,y in zip(u,v))
def mul(J,u): return tuple(dot(r,u) for r in J)
def transpose(J,f): return tuple(dot(col,f) for col in zip(*J))
def pack(xs): return list(map(str,xs))
def scalar(j,f,d):
    step=j*d
    q=j*f
    return dict(output_step=str(step),projected=str(q),balance=str(-q),work=str(q*d),
                reciprocal=None if j==0 else str(F(1,j)))
def paired(J,f,d):
    w=mul(J,d); q=transpose(J,f)
    if dot(f,w)!=dot(q,d): raise ValueError('work mismatch')
    return {'output_step':pack(w),'projected':pack(q),'work':str(dot(f,w))}
def rank_one():
    J=((1,2),(2,4))
    a=transpose(J,(3,0)); b=transpose(J,(1,1))
    v=transpose(J,(-2,1))
    return {'first':pack(a),'second':pack(b),'invisible':pack(v),'target_1_0':'incompatible',
            'input_null':pack(mul(J,(-2,1)))}
def branch():
    out={}
    for k in (4,-4):
        s=F(-6,4*k)
        r=scalar(s,8,1)
        out[str(k)]={'m':str(s),'Q':r['projected'],'balance':r['balance'],'work':r['work']}
    return out
def grids():
    n=0; zero=0
    code=hashlib.sha256()
    vels=((-2,1),(0,0),(1,0),(0,1),(2,-3))
    forces=((1,0),(0,1),(0,0),(-2,1),(F(3,2),-2))
    for (a,b,c,d),v,f in product(product(range(-2,3),repeat=4),vels,forces):
        J=((a,b),(c,d))
        u=paired(J,f,v)
        W=F(u['work'])
        q=transpose(J,f)
        code.update((';'.join(pack((*q,W)))+'\n').encode('ascii'))
        zero+=W==0
        n+=1
    return [n,zero,code.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    J=((2,-1),(1,3)); f=(4,-2); u=(2,1)
    scaled=((4,-2),(F(1,2),F(3,2)))
    cases={'positive':scalar(F(3,2),4,2),'negative':scalar(F(-1,2),4,2),
           'zero':scalar(0,2,1)}
    R=(-3,2); dt=(2,3)
    small=F(1,2)
    out={'schema':'Z063.paper.v1','scope':'synthetic-work-only',
         'scalar':cases,'matrix':paired(J,f,u),'scaled':paired(scaled,(2,-4),u),
         'rank_one':rank_one(),
         'reaction':{'R':pack(R),'tangent':pack(dt),'work':str(dot(R,dt)),
                     'nonadmissible_work':str(dot(R,(0,1)))},
         'branch':branch(),
         'finite':{'square_step':str(small**2),'local_work':'0','finite_work':str(2*small**2),
                   'unit_path_forward':'2','unit_path_back':'-2','axis_first':['1','-1']},
         'rotation':{'generalized':str(dot((-4,3),(2,1))),'radial':str(dot((-4,3),(3,4))),
                     'rotated':str(dot((-3,-4),(-1,2)))},
         'grid':grids()}
    dst=Path(sys.argv[1]); dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
