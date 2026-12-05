from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
cards={
 'A': (('1','2','3','4','5','6'),(3,3,3,-2,-2,-2),2,1,('2','3','3','2','1','0')),
 'B': (('1','2','3','4','5','6'),(3,3,3,-2,-2,-2),1,2,('1','2','3','1','-1','-2')),
 'C': (('1/2','3/2','2','3'),(2,2,-2,-2),2,1,('1','2','3/2','1/2')),
 'M': (('1','2','3','4','5','6'),(-3,-3,-3,2,2,2),1,2,('-2','-3','-3','-2','-1','0')),
}
sums={'A':(2,6,None,None,'1','9','30'),'B':(3,5,5,6,'3','4','15')}
fixed_joint={
 'overlap':(('1','3'),('1','2'),'1','1','1'),
 'conflict':(('5/2','4'),None,None,'5/2','2'),
 'point':(('2','4'),('2','2'),'2','2','2')}
def ck(ok,label):
    if not ok: raise SystemExit('reject: '+label)
def closed(y,q,a,b,h):
    lo,hi=y-b*h,y+a*h
    if q<lo: return lo,'fall'
    if q>hi: return hi,'rise'
    return q,'track'
def verify(obj):
    ck(set(obj)=={'schema','columns','cards','joint','summary','grid','invalid'} and obj['schema']=='Z055.paper.v1','schema')
    ck(obj['columns']=='t dt old q lo hi applied delta abs_gap branch'.split() and set(obj['cards'])==set(cards),'columns')
    for key,(ts,qs,a,b,expected) in cards.items():
        px,pt=F(0),F(0)
        result=[]
        for t,q,x in zip(map(F,ts),qs,map(F,expected)):
            h=t-pt
            y,bname=closed(px,q,a,b,h)
            ck(y==x,key+' hand result')
            result.append(list(map(str,(t,h,px,q,px-b*h,px+a*h,x,x-px,abs(q-x))))+[bname])
            px,pt=x,t
        ck(obj['cards'][key]==result,key+' rows')
    ck(obj['summary']=={k:dict(zip(('up_target','nonpositive','strict_negative','down_target','early_abs','late_abs','square'),v)) for k,v in sums.items()},'events')
    ck(obj['joint']=={k:dict(rate=list(r),joint=list(j) if j else None,value=x,amplitude_first=s,rate_first=t)
                      for k,(r,j,x,s,t) in fixed_joint.items()},'joint')
    n=0
    for y,q,a,b,h in product(range(-3,4),range(-3,4),(0,F(1,2),1,2),(0,F(1,2),1,2),(F(1,2),1,2)):
        x,s=closed(y,q,a,b,h)
        ck(0< h and -b<= (x-y)/h <=a and min(y,q)<=x<=max(y,q),'budget')
        for c in (-7,9):
            ck(closed(y+c,q+c,a,b,h)==(x+c,s),'translation')
        # Constant target residual budget, not calling a composed generator.
        remain=max(0,abs(q-y)-h*(a if q>=y else b))
        ck(abs(q-x)==remain,'distance')
        u,_=closed(y,q,a,b,F(h,3))
        ck(closed(u,q,a,b,F(2*h,3))[0]==x,'constant split')
        m,rev=closed(-y,-q,b,a,h)
        ck(m==-x and rev=={'rise':'fall','fall':'rise','track':'track'}[s],'mirror')
        n+=1
    ck(obj['grid']==n==2352 and obj['invalid']==4,'grid and invalid')
    print(f'OK: 4 hand trajectories + 3 interval cards, {n} grid frames and {2*n} shifts')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
