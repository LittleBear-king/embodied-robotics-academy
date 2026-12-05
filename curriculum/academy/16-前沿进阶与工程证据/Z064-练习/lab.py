from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def scaled(a,k): return tuple(x*k for x in a)
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def R(p): return -p[1],p[0]
def mirror(p): return p[0],-p[1]
def rec(O,P,V):
    r=sub(P,O)
    t=cross(r,V)
    n=dot(V,V)
    return {'torque':str(t),'norm2':str(n),'arm2':None if n==0 else str(F(t*t,n)),
            'signed_side':None if n==0 else int(t>0)-int(t<0)}
def main_cards():
    O=(0,0)
    pts=((5,0),(3,4),(0,5),(-3,4),(-5,0))
    fs={'down':lambda p:(0,-4),'right':lambda p:(4,0),
        'tangent':lambda p:scaled(R(p),F(4,5)),
        'radial':lambda p:scaled(p,F(4,5))}
    return {k:[rec(O,p,v(p)) for p in pts] for k,v in fs.items()}
def fixed():
    O=(0,0); P=(3,4); V=(3,-4)
    r=sub(P,O); norm=dot(V,V)
    foot=sub(r,scaled(V,F(dot(r,V),norm)))
    down=(0,-4); new=(2,0); along=(0,2)
    couple=[((1,0),(0,2)),((-1,0),(0,-2))]
    net=add(couple[0][1],couple[1][1])
    return {'oblique':rec(O,P,V),'foot':[str(x) for x in foot],
            'shared_line':rec(O,add(P,V),V),'zero':rec(O,P,(0,0)),
            'old_origin':rec(O,P,down),'new_origin':rec(new,P,down),'along_origin':rec(along,P,down),
            'rotated':rec(R(O),R(P),R(down)),
            'same_line_diff_radius':['25','36'],
            'couple':{'net':[str(k) for k in net],
                      'torque':str(sum(cross(sub(p,O),f) for p,f in couple)),
                      'shifted':str(sum(cross(sub(p,new),f) for p,f in couple))},
            'range':{'world_right_half_end':['0','0'],'world_right_half_all':['-20','0'],
                     'paired':['-15','-15'],'unpaired_outer':['-25','-9']}}
def grid():
    n=0; code=hashlib.sha256()
    Oset=list(product(range(-2,3),repeat=2))
    for O,P,V in product(Oset,Oset,((0,0),(1,0),(0,-1),(2,1),(-3,4),(3,-4))):
        a=rec(O,P,V)
        t=F(a['torque'])
        if rec(R(O),R(P),R(V))!=a or rec(O,add(P,V),V)!=a: raise ValueError('invariance')
        if F(rec(mirror(O),mirror(P),mirror(V))['torque'])!=-t: raise ValueError('orientation')
        proj=rec(O,P,scaled(V,2))
        if F(proj['torque'])!=2*t or proj['arm2']!=a['arm2']: raise ValueError('scale')
        code.update(f"{a['torque']};{a['arm2']}\n".encode('ascii'))
        n+=1
    return [n,code.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z064.paper.v1','scope':'synthetic-moment-only','poses':main_cards(),
         'fixed':fixed(),'grid':grid()}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
