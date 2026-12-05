from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
def encode(x): return None if x is None else str(x)
cards={
 'A': (list(range(7)),[0,0,0,3,3,3,3],list(range(7))),
 'B': (list(range(6)),[1,-1,1,-1,1,-1],list(range(6))),
 'C': (list(range(7)),[0,1,None,3,4,5,6],list(range(7))),
 'D': ([0,1,3,4],[0,1,9,16],[0,1,3,4]),
 'E': ([0,1,3,4],[0,0,6,6],[0,1,3,4]),
 'L': ([0,1,2,3],[0,1,2,3],[0,1,4,3]),
}
fields=('raw','mean','weighted','ema','center')
def frame(v,t,a,i,j,tag):
    return {'v':str(v),'tag':str(t[tag]),'available':str(max(a[i:j+1])),
            'support':[str(t[i]),str(t[j])]}
def run(T,P,A):
    if len(T)!=len(P) or len(T)!=len(A) or not T or any(u>=v for u,v in zip(T,T[1:])) or any(x<y for x,y in zip(A,T)):
        raise ValueError('invalid clocks or lengths')
    t,p,a=list(map(F,T)),[None if x is None else F(x) for x in P],list(map(F,A))
    rows=[{k:None for k in fields} for _ in t]
    d=[None]*len(t)
    ema=None
    for k in range(1,len(t)):
        if p[k] is None or p[k-1] is None:
            ema=None
            continue
        d[k]=(p[k]-p[k-1])/(t[k]-t[k-1])
        rows[k]['raw']=frame(d[k],t,a,k-1,k,k)
        if ema is None:
            start=k-1
            ema=d[k]
        else:
            ema=(ema+d[k])/2
        rows[k]['ema']=frame(ema,t,a,start,k,k)
        if k>=3 and None not in d[k-2:k+1]:
            m=sum(d[k-2:k+1])/3
            w=sum(d[i]*(t[i]-t[i-1]) for i in range(k-2,k+1))/(t[k]-t[k-3])
            rows[k]['mean']=frame(m,t,a,k-3,k,k)
            rows[k]['weighted']=frame(w,t,a,k-3,k,k)
    for k in range(1,len(t)-1):
        if None not in p[k-1:k+2] and t[k]-t[k-1]==t[k+1]-t[k]:
            rows[k]['center']=frame((p[k+1]-p[k-1])/(t[k+1]-t[k-1]),t,a,k-1,k+1,k)
    return rows
def stats():
    ds=[]
    for positions in product((-1,1),repeat=4):
        raw=[F(v-u) for u,v in zip(positions,positions[1:])]
        ds.append((raw[0],raw[1],sum(raw)/3))
    return [str(sum(v*v for v,w,z in ds)/16),str(sum(v*w for v,w,z in ds)/16),
            str(sum(z*z for v,w,z in ds)/16)]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    bad=0
    for tt,pp,aa in (([0,0],[0,0],[0,0]),([1,0],[0,0],[1,0]),([0],[0],[ -1]),([0,1],[0],[0,1])):
        try: run(tt,pp,aa)
        except ValueError: bad+=1
    out={'schema':'Z056.paper.v1','cards':{k:run(*v) for k,v in cards.items()},'noise':stats(),'invalid':bad}
    dst=Path(sys.argv[1]); dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
