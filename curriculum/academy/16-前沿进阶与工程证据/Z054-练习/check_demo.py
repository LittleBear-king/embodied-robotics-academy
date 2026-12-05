from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

cols='k B I v q u gap cut touch freeze take recalc I_next'.split()
names=('plain','conditional','back')
inputs={
 'main':(0,(2,2,2,-1,-1,0,0),(0,)*7,3,1),
 'mirror':(0,(-2,-2,-2,1,1,0,0),(0,)*7,3,-1),
 'cross':(1,(3,0,0),(0,)*3,1,1),
 'offset':(1,(0,0),(3,0),0,1),
}
# next I, applied output, cuts, freeze count, first release
fixed={
 'main':(((2,4,6,5,4,4,4),(0,2,2,2,2,2,2),5,0,None),
         ((2,2,2,1,0,0,0),(0,2,2,2,1,0,0),0,2,4),
         ((2,4,4,1,0,0,0),(0,2,2,2,1,0,0),2,0,4)),
 'cross':(((4,4,4),(1,2,2),2,0,None),
          ((4,4,4),(1,2,2),2,0,None),
          ((4,2,2),(1,2,2),1,0,None)),
 'offset':(((1,1),(2,1),1,0,1),
           ((1,1),(2,1),1,0,1),
           ((-1,-1),(2,-1),1,0,1)),
}
fixed['mirror']=tuple((tuple(-x for x in I),tuple(-x for x in U),cut,fr,rel)
                      for I,U,cut,fr,rel in fixed['main'])

def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)

def decomposition(I,B,v,lo,hi,g,policy):
    q=B+I
    lower_debt=max(lo-q,0)
    upper_debt=max(q-hi,0)
    u=q+lower_debt-upper_debt
    is_blocked=False
    if policy=='conditional' and v:
        is_blocked = (q-(hi if v>0 else lo))*v >= 0
    if policy=='back':
        # Convex or affine blend evaluated without explicitly using gap.
        new = (1-g)*I+g*(u-B)+v
    else:
        new=I if is_blocked else I+v
    return q,u,lower_debt-upper_debt,is_blocked,new

def verify(obj):
    ck(set(obj)=={'columns','schema','grid','cases'} and obj['schema']=='Z054.paper.v1','schema')
    ck(obj['columns']==cols and set(obj['cases'])==set(inputs),'fields')
    for key,(start,vs,bs,first,side) in inputs.items():
        ck(set(obj['cases'][key])==set(names),key)
        for name,(new_cards,applied,cuts,freezes,rel) in zip(names,fixed[key]):
            I=start
            rows=[]
            for k,(v,B,new_ref,u_ref) in enumerate(zip(vs,bs,new_cards,applied)):
                q,u,gap,block,new=decomposition(I,B,v,-2,2,1,name)
                ck((new,u)==(new_ref,u_ref),key+' hand card')
                vals=(B,I,v,q,u,gap)
                take=0 if block else v
                recalc=new-I-take
                rows.append([k,*map(str,vals),bool(gap),abs(u)==2,block,str(take),str(recalc),str(new)])
                I=new
            checkrel=next((k for k,u in enumerate(applied) if k>=first and side*u<2),None)
            ck(checkrel==rel,key+' hand release')
            ck(obj['cases'][key][name]==dict(rows=rows,cuts=cuts,freezes=freezes,release=rel,end=str(I)),
               key+'/'+name)
    count=0
    for I,B,v,(lo,hi),g,mode in product((-3,-1,F(1,2),0,2,4),(-2,0,1),(-2,0,F(1,2),2),
                                       ((-2,2),(-1,2),(0,0)),(0,F(1,2),1,2),names):
        q,u,gap,stop,j=decomposition(I,B,v,lo,hi,g,mode)
        for shift in (-7,11):
            b=decomposition(I,B+shift,v,lo+shift,hi+shift,g,mode)
            ck(b==(q+shift,u+shift,gap,stop,j),'translation')
        if lo<q<hi:
            ck(j==I+v and gap==0 and not stop,'strict interior')
        if mode=='back' and g==1:
            ck(j==u-B+v,'one-step tracking identity')
        count+=1
    ck(count==obj['grid']==2592,'grid')
    print(f'OK: 12 independent hand cards, {count} grid frames, {2*count} translation checks')

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
