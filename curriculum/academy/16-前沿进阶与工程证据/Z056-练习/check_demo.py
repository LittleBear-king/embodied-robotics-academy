from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

cards={
 'A': ([0,0,0,3,3,3,3],list(range(7)),list(range(7))),
 'B': ([1,-1,1,-1,1,-1],list(range(6)),list(range(6))),
 'C': ([0,1,None,3,4,5,6],list(range(7)),list(range(7))),
 'D': ([0,1,9,16],[0,1,3,4],[0,1,3,4]),
 'E': ([0,0,6,6],[0,1,3,4],[0,1,3,4]),
 'L': ([0,1,2,3],[0,1,2,3],[0,1,4,3]),
}
anchor={
 'A':{'raw':(None,'0','0','3','0','0','0'),'mean':(None,None,None,'1','1','1','0'),
      'ema':(None,'0','0','3/2','3/4','3/8','3/16'),'center':(None,'0','3/2','3/2','0','0',None)},
 'C':{'raw':(None,'1',None,None,'1','1','1'),'mean':(None,None,None,None,None,None,'1'),
      'ema':(None,'1',None,None,'1','1','1'),'center':(None,None,None,None,'1','1',None)},
 'E':{'mean':(None,None,None,'1'),'weighted':(None,None,None,'3/2'),'center':(None,)*4},
}
def ck(ok,label):
    if not ok: raise SystemExit('reject: '+label)
def oracle(P,T,A,k,method):
    p=[None if x is None else F(x) for x in P]
    t=list(map(F,T))
    def s(i,j): return (p[j]-p[i])/(t[j]-t[i])
    if method=='center':
        i,j=k-1,k+1
        if i<0 or j>=len(p) or None in p[i:j+1] or t[i]+t[j]!=2*t[k]: return None
        vals=s(i,j)
    else:
        j=k
        i=k-(3 if method in ('mean','weighted') else 1)
        if i<0 or None in p[i:j+1]: return None
        if method=='raw':
            vals=s(i,j)
        elif method=='weighted':
            vals=s(i,j)
        elif method=='mean':
            vals=sum(s(b-1,b) for b in range(i+1,j+1))/3
        else:
            while i and p[i-1] is not None: i-=1
            # Unrolled exponential history with a distinct initialization weight.
            vals=s(i,i+1)*F(1,2)**(j-i-1)
            vals+=sum(s(b-1,b)*F(1,2)**(j-b+1) for b in range(i+2,j+1))
    return {'v':str(vals),'tag':str(t[k]),'available':str(max(A[i:j+1])),
            'support':[str(t[i]),str(t[j])]}
def validate(obj):
    ck(set(obj)=={'schema','cards','noise','invalid'} and obj['schema']=='Z056.paper.v1','schema')
    ck(set(obj['cards'])==set(cards) and obj['invalid']==4,'case set')
    fields=('raw','mean','weighted','ema','center')
    for key,(p,t,a) in cards.items():
        out=[{m:oracle(p,t,a,k,m) for m in fields} for k in range(len(p))]
        ck(out==obj['cards'][key],key+' independent history')
        for m,ref in anchor.get(key,{}).items():
            ck(tuple(None if r[m] is None else r[m]['v'] for r in out)==ref,key+' hand card')
    ck(obj['cards']['A'][2]['center']['available']=='3' and obj['cards']['L'][1]['center']['available']=='4','availability')
    raw_var,adj_cov,end_var=0,0,0
    for n in product((-1,1),repeat=4):
        raw_var+=(n[1]-n[0])**2
        adj_cov+=(n[1]-n[0])*(n[2]-n[1])
        end_var+=F(n[-1]-n[0],3)**2
    ck([str(F(s,16)) for s in (raw_var,adj_cov,end_var)]==obj['noise']==['2','-1','2/9'],'noise')
    total=0
    for p in product((None,-1,0,2),repeat=4):
        for t in ([0,1,2,3],[0,1,3,4],[0,2,3,5]):
            for m in fields:
                for k in range(4):
                    source=oracle(p,t,t,k,m)
                    z=oracle([None if x is None else F(x)+5 for x in p],t,t,k,m)
                    v=oracle(p,[3*x for x in t],[3*x for x in t],k,m)
                    ck(z==source,'position translation')
                    if source:
                        ck(v is not None and F(source['v'])==3*F(v['v']) and
                           F(source['available'])*3==F(v['available']),'time scaling')
                    else:
                        ck(v is None,'null scales')
                    total+=1
    print(f'OK: 6 independent hand/availability cards, 16 noise draws, {total} shift/scale checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
