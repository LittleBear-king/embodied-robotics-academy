from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def pack(x): return list(map(str,x))
def apply(J,d): return tuple(dot(r,d) for r in J)
def trans(J,f): return tuple(dot(col,f) for col in zip(*J))
def combine(*v): return tuple(sum(x) for x in zip(*v))
def one(r,s,n,t,lam,d):
    J=((1,0,-r[1],s[0]),(0,1,r[0],s[1]))
    Fw=tuple(nk*lam[0]+tk*lam[1] for nk,tk in zip(n,t))
    q=trans(J,Fw)
    xy=apply(J,d)
    if dot(Fw,xy)!=dot(q,d): raise ValueError('virtual power')
    return {'F_world':pack(Fw),'Q':pack(q),'point_step':pack(xy),'work':str(dot(Fw,xy))}
def status(g,n,t,mu=F(1,2)):
    if g is None or n is None or t is None: return 'unknown'
    if g<0: return 'invalid_gap'
    if n<0: return 'invalid_normal'
    if g>0 and (n!=0 or t!=0): return 'separation_load'
    if abs(t)>mu*n: return 'outside_tangent'
    return 'permitted'
def cards():
    d=(1,-1,2,2)
    a=one((2,1),(F(-1,2),1),(F(3,5),F(4,5)),(F(4,5),F(-3,5)),(5,1),d)
    b=one((-1,1),(1,0),(0,1),(1,0),(2,-1),d)
    q=combine(map(F,a['Q']),map(F,b['Q']))
    s=F(1)
    rnew=(q[0],q[1],q[2]-s*q[1],q[3])
    dnew=(d[0],d[1]+s*d[2],d[2],d[3])
    f=(2,-1)
    w1=dot(f,(3,1)); w2=dot(tuple(-x for x in f),(2,1))
    split=[pack((i,4-2*i,i)) for i in (0,1,2)]
    return {'dv':pack(d),'A':a,'B':b,'sum':pack(q),'sum_work':str(dot(q,d)),
            'shift':{'Q':pack(rnew),'dv':pack(dnew),'work':str(dot(rnew,dnew))},
            'two_objects':{'individual':pack((w1,w2)),'sum':str(w1+w2),
                           'relative':'2','co_moving_total':'0'},
            'distribution':{'samples':split,'total':'4','moment':'0','central_projection':['0','4'],
                            'unique':False},
            'status':{k:status(*v) for k,v in {
                'A':(0,5,1),'B':(0,2,-1),'negative':(0,-1,0),
                'outside':(0,2,F(-3,2)),'zero_on_boundary':(0,0,0),'separated_zero':(1,0,0),
                'separated_nonzero':(1,1,0),'unknown':(None,None,None),'penetration':(-1,0,0)}.items()},
            'impulse':{'matched':'3','end_only':'4','unequal_correct':'5','unequal_swapped':'4'},
            'reduced':{'full':['1','3'],'independent':'7','addition_null':['-2','1']}}
def grid():
    g=hashlib.sha256(); n=0
    positions=list(product(range(-2,3),repeat=2))
    axes=(((0,1),(1,0)),((1,0),(0,1)),((F(3,5),F(4,5)),(F(4,5),F(-3,5))))
    qs=((0,0),(1,0),(0,1),(F(-1,2),1),(2,-1))
    coeffs=((0,0),(1,0),(1,-1),(2,1),(3,-2),(5,1))
    for r,s,(normal,tangent),lam in product(positions,qs,axes,coeffs):
        result=one(r,s,normal,tangent,lam,(1,-1,2,2))
        g.update((';'.join(result['Q']+[result['work']])+'\n').encode('ascii'))
        n+=1
    return [n,g.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z068.paper.v1','scope':'synthetic-contact-load-only','fixed':cards(),'grid':grid()}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
