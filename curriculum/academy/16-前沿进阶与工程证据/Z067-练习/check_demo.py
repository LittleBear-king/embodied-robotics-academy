from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def integral(a,b,T):
    return sum(F(x*y,i+j+1)*T**(i+j+1) for i,x in enumerate(a) for j,y in enumerate(b))
def work(T,EI,a,k):
    return integral(a,k,T)/EI
def virtual(L,EI,p,m):
    B=(p*L+m,-p)
    translation=work(L,EI,B,(L,-1))
    rotation=work(L,EI,B,(1,))
    energy=work(L,EI,B,B)/2
    return translation,rotation,energy
def validate(z):
    ck(set(z)=={'schema','scope','fixed','grid'} and z['schema']=='Z067.paper.v1'
       and z['scope']=='synthetic-compliance-only','schema')
    L=F(2); EI=F(80); P=F(3); a=F(1)
    cases={k:list(map(str,virtual(L,EI,p,m))) for k,p,m in (('point',3,0),
           ('moment',0,4),('mixed',2,2))}
    U=(P*L/2,-P,P/(2*L))
    cases['uniform']=list(map(str, (work(L,EI,U,(L,-1)),work(L,EI,U,(1,)),work(L,EI,U,U)/2)))
    V=(P*a,-P)
    cases['mid']=list(map(str,(work(a,EI,V,(L,-1)),work(a,EI,V,(1,)),work(a,EI,V,(a,-1)))))
    ck(cases=={'point':['1/10','3/40','3/20'],'moment':['1/10','1/10','1/5'],
               'mixed':['7/60','1/10','13/60'],'uniform':['3/80','1/40','9/400'],
               'mid':['1/32','3/160','1/80']},'hand outcomes')
    fixed={'matrix':[['1/30','1/40'],['1/40','1/40']],'det':'1/4800','cases':cases,
         'axial':{'compliance':'1/20','force2_x':'1/10'},
         'proxy':{'training':'tip-point-force-to-tip-translation','p3_x':'1/10','angle':None,
                  'uniform_gap':'1/16','mid_gap':'11/160'},
         'networks':{'virtual':'1/20','series':'1/12','parallel':'1/50'},
         'nonlinear':{'origin_tangent':'1/30','load2_x':'11/150','load2_secant':'11/300',
                      'load2_tangent':'13/300'},
         'boundary':{'unblocked':['4/7','-2/7'],'blocked':['1/2','0'],'reaction_magnitude':'1/2'}}
    ck(z['fixed']==fixed,'fixed compliance and holdout roles')
    c=z['fixed']['matrix']
    a,b=map(F,c[0]); d,e=map(F,c[1])
    ck(a*e-b*d==F(1,4800) and a>0 and b==d,'positive definite and reciprocal')
    X,Y=map(F,z['fixed']['boundary']['unblocked'])
    ck(4*X+Y==2 and X+2*Y==0,'free boundary')
    X,Y=map(F,z['fixed']['boundary']['blocked'])
    ck(4*X+Y==2 and Y==0 and X+2*Y==F(1,2),'locked boundary')
    ck(F(1,10)-F(cases['uniform'][0])==F(1,16) and
       F(1,10)-F(cases['mid'][0])==F(11,160),'held-out discrepancy')
    ck(F(2,80)*2==F(1,20) and F(1,20)+F(1,30)==F(1,12) and (20+30)*F(1,50)==1,'sign and series/parallel')
    batch=[]
    for L,EI,P,M in product(map(F,range(1,5)),map(F,(20,40,80)),range(-4,5),range(-3,4)):
        x,q,U=virtual(L,EI,P,M)
        ck(U==(P*x+M*q)/2,'independent energy')
        batch.append(f'{x};{q};{U}\n')
    ck(z['grid']==[len(batch),hashlib.sha256(''.join(batch).encode('ascii')).hexdigest()]
       and len(batch)==756,'grid')
    print('OK: 5 load cards, stiffness/energy/boundary/holdout cards, 756 independent virtual-load integrals')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
