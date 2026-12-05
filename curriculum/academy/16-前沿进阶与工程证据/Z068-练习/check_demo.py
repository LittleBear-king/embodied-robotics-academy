from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def comp(v,n,t,l):
    return l[0]*(v[0]*n[0]+v[1]*n[1])+l[1]*(v[0]*t[0]+v[1]*t[1])
def oracle(r,s,n,t,l,x=(1,-1,2,2)):
    directions=((1,0),(0,1),(-r[1],r[0]),s)
    q=tuple(comp(v,n,t,l) for v in directions)
    dx=sum(k*v[0] for k,v in zip(x,directions))
    dy=sum(k*v[1] for k,v in zip(x,directions))
    f=q[0],q[1]
    ck(q[2]==r[0]*f[1]-r[1]*f[0],'independent moment')
    ck(comp((dx,dy),n,t,l)==sum(a*b for a,b in zip(q,x)),'virtual load')
    return dict(F_world=list(map(str,f)),Q=list(map(str,q)),point_step=list(map(str,(dx,dy))),
                work=str(dx*f[0]+dy*f[1]))
def validate(z):
    ck(set(z)=={'schema','scope','fixed','grid'} and z['schema']=='Z068.paper.v1' and
       z['scope']=='synthetic-contact-load-only','schema')
    A=oracle((2,1),(F(-1,2),1),(F(3,5),F(4,5)),(F(4,5),F(-3,5)),(5,1))
    B=oracle((-1,1),(1,0),(0,1),(1,0),(2,-1))
    ck(A['F_world']==['19/5','17/5'] and B['F_world']==['-1','2'],'hand world')
    ck(A['work']=='47/5' and B['work']=='-7','hand work')
    fixed={'dv':['1','-1','2','2'],'A':A,'B':B,'sum':['14/5','27/5','2','1/2'],'sum_work':'12/5',
           'shift':{'Q':['14/5','27/5','-17/5','1/2'],'dv':['1','1','2','2'],'work':'12/5'},
           'two_objects':{'individual':['5','-3'],'sum':'2','relative':'2','co_moving_total':'0'},
           'distribution':{'samples':[['0','4','0'],['1','2','1'],['2','0','2']],
                           'total':'4','moment':'0','central_projection':['0','4'],'unique':False},
           'status':{'A':'permitted','B':'permitted','negative':'invalid_normal',
                     'outside':'outside_tangent','zero_on_boundary':'permitted','separated_zero':'permitted',
                     'separated_nonzero':'separation_load','unknown':'unknown','penetration':'invalid_gap'},
           'impulse':{'matched':'3','end_only':'4','unequal_correct':'5','unequal_swapped':'4'},
           'reduced':{'full':['1','3'],'independent':'7','addition_null':['-2','1']}}
    ck(z['fixed']==fixed,'primary / mode / reference / load cards')
    ck(tuple(F(x)+F(y) for x,y in zip(A['Q'],B['Q']))==tuple(map(F,fixed['sum'])),'sum by point')
    shifted=fixed['shift']
    ck(sum(F(a)*F(b) for a,b in zip(shifted['Q'],shifted['dv']))==F(12,5),'shifted virtual work')
    for r in fixed['distribution']['samples']:
        a,b,c=map(F,r)
        ck(min(a,b,c)>=0 and a+b+c==4 and c==a,'equal gross wrench')
    n=0; rows=[]
    positions=list(product(range(-2,3),repeat=2))
    axes=(((0,1),(1,0)),((1,0),(0,1)),((F(3,5),F(4,5)),(F(4,5),F(-3,5))))
    qs=((0,0),(1,0),(0,1),(F(-1,2),1),(2,-1))
    coeffs=((0,0),(1,0),(1,-1),(2,1),(3,-2),(5,1))
    for r,s,(normal,tangent),lam in product(positions,qs,axes,coeffs):
        z1=oracle(r,s,normal,tangent,lam)
        rows.append(';'.join(z1['Q']+[z1['work']])+'\n')
        n+=1
    ck(z['grid']==[n,hashlib.sha256(''.join(rows).encode('ascii')).hexdigest()] and n==2250,'case-by-case')
    print('OK: contact modes, 2 contact powers, reference/relative/distribution/impulse checks, 2250 point-work cards')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
