from fractions import Fraction as F
from itertools import product, combinations
from pathlib import Path
import json,sys
cards={'under':(2,1,1,None,0),'matched':(2,2,1,None,0),'over':(2,3,1,None,0),
       'cap':(2,3,1,3,0),'scale':(2,2,F(1,2),None,0),
       'heavy':(4,2,1,None,0),'bias':(2,2,1,None,-2)}
anchors={'under':('2','0','2'), 'matched':('4','0','0'), 'over':('6','0','-2'),
         'cap':('3','0','1'), 'scale':('2','0','2'), 'heavy':('2','0','2'), 'bias':('-4','-4','8')}
fits={
 'single_ratio':([2,2],[1,1],None), 'single_bias':([2,2],[1,1],None),
 'ratio':([2,-2],[1,-1],['1/2','0']),'bias':([2,-2],[1,-3],['1','-1']),
 'aligned':([2,0,-2,0],[2,0,-2,0],['1','0']), 'shifted':([2,0,-2,0],[0,2,0,-2],['0','0'])}
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def force(req,ratio,cap):
    v=req*ratio
    if cap is not None and abs(v)>cap: return cap if v>0 else -cap
    return v
def verify(obj):
    ck(set(obj)=={'schema','columns','cards','fit','interval','grid'} and obj['schema']=='Z057.paper.v1','schema')
    ck(obj['columns']=='a_ref requested applied a_actual x_ref v_ref x_actual v_actual ex ev ea mass_gap application_gap external_gap'.split(),'columns')
    ck(set(obj['cards'])==set(cards) and set(obj['fit'])==set(fits),'case sets')
    for key,(m,hat,e,cap,d) in cards.items():
        X=V=x=v=F(0)
        rows=[]
        for r in (2,0,-2,0):
            q=hat*r
            u=force(q,e,cap)
            a=F(u+d,m)
            vp=v+a
            Vp=V+r
            dx=(v+vp)/2
            x+=dx
            X+=(V+Vp)/2
            ck((u+d)*dx==F(m,2)*(vp*vp-v*v),key+' work')
            v,V=vp,Vp
            e1=F((m-hat)*r,m); e2=F(q-u,m); e3=F(-d,m)
            ck(r-a==e1+e2+e3,key+' balance')
            rows.append(list(map(str,(r,q,u,a,X,V,x,v,X-x,V-v,r-a,e1,e2,e3))))
        ck(tuple(rows[-1][6:9])==anchors[key],key+' terminal hand card')
        ck(obj['cards'][key]==rows,key+' rows')
    for key,(x,y,c) in fits.items():
        ds=list((x[i]-x[j],y[i]-y[j]) for i,j in combinations(range(len(x)),2))
        denom=sum(a*a for a,b in ds)
        pred=None
        if denom:
            g=F(sum(a*b for a,b in ds),denom)
            pred=[str(g),str(F(sum(y)-g*sum(x),len(x)))]
        ck(c==pred==obj['fit'][key],key+' explicit fit')
    ratios=[F(3,m) for m in (2,4)]
    def rng(a): return list(map(str,(min(a),max(a))))
    ck(obj['interval']==dict(ratio=rng(ratios),positive=rng([2*g for g in ratios]),
          negative=rng([-2*g for g in ratios]),paired_end_velocity=rng([2*g-2*g for g in ratios])),'interval')
    n=0
    for m,hat,eta,cap,d,r,h in product((1,2,4),(0,1,2,3),(F(1,2),1,2),
                                       (None,1,3),(-1,0,2),(-2,0,2),(F(1,2),1,2)):
        q=hat*r; u=force(q,eta,cap)
        a=F(u+d,m)
        v0=F(-1); v1=v0+h*a
        dx=F(h,2)*(v0+v1)
        t=F(h,3); vm=v0+t*a
        dx2=t*(v0+vm)/2+(h-t)*(vm+v1)/2
        ck(dx==dx2 and (u+d)*dx==F(m,2)*(v1*v1-v0*v0),'independent split/work')
        ck((m-hat)*r+q-u-d==m*(r-a),'force balance')
        n+=1
    ck(obj['grid']==n==2916,'grid size')
    print(f'OK: 7 hand paths + 6 fit cards, {n} force/work and split checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
