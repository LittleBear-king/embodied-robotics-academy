from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
cards={'under':(2,1,1,None,0),'matched':(2,2,1,None,0),'over':(2,3,1,None,0),
       'cap':(2,3,1,3,0),'scale':(2,2,F(1,2),None,0),
       'heavy':(4,2,1,None,0),'bias':(2,2,1,None,-2)}
hyp={
 'single_ratio':([2,2],[1,1]), 'single_bias':([2,2],[1,1]),
 'ratio':([2,-2],[1,-1]),'bias':([2,-2],[1,-3]),
 'aligned':([2,0,-2,0],[2,0,-2,0]), 'shifted':([2,0,-2,0],[0,2,0,-2])}
def one(m,hat,eta,cap,H,ref):
    req=hat*ref
    act=eta*req
    if cap is not None: act=max(-cap,min(cap,act))
    a=F(act+H,m)
    components=((1-F(hat,m))*ref,F(req-act,m),-F(H,m))
    return req,act,a,components
def step(x,v,a,h):
    return x+v*h+F(a)*h*h/2,v+a*h
def rollout(config):
    X,V,x,v=F(0),F(0),F(0),F(0)
    rows=[]
    for ref in (2,0,-2,0):
        req,act,a,abc=one(*config,ref)
        X,V=step(X,V,ref,1)
        x,v=step(x,v,a,1)
        rows.append(list(map(str, (ref,req,act,a,X,V,x,v,X-x,V-v,ref-a,*abc))))
    return rows
def fit(q,y):
    q=list(map(F,q)); y=list(map(F,y)); n=len(q)
    a=sum(q)/n; b=sum(y)/n
    v=sum((x-a)**2 for x in q)
    if not v: return None
    g=sum((x-a)*(z-b) for x,z in zip(q,y))/v
    return [str(g),str(b-g*a)]
def verify_grid():
    n=0
    for m,hat,eta,cap,H,ref,h in product((1,2,4),(0,1,2,3),(F(1,2),1,2),
           (None,1,3),(-1,0,2),(-2,0,2),(F(1,2),1,2)):
        q,u,a,parts=one(m,hat,eta,cap,H,ref)
        if sum(parts)!=ref-a: raise ValueError('residual decomposition')
        x,v=step(F(2),F(-1),a,h)
        xl,vl=step(F(2),F(-1),a,h/2)
        if step(xl,vl,a,h/2)!=(x,v): raise ValueError('split')
        n+=1
    return n
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1])
    interval={'ratio':['3/4','3/2'],'positive':['3/2','3'],'negative':['-3','-3/2'],'paired_end_velocity':['0','0']}
    out={'schema':'Z057.paper.v1','columns':'a_ref requested applied a_actual x_ref v_ref x_actual v_actual ex ev ea mass_gap application_gap external_gap'.split(),
         'cards':{key:rollout(p) for key,p in cards.items()},'fit':{k:fit(*v) for k,v in hyp.items()},
         'interval':interval,'grid':verify_grid()}
    dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
