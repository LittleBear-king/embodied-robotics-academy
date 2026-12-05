from fractions import Fraction as F
from itertools import product,combinations
from pathlib import Path
import json,sys,hashlib
rows={'A':((-1,0,0),-1),'B':((0,-1,0),-1),'C':((1,1,0),1),
      'D':((0,0,-1),-1),'E':((0,0,1),0)}
cores=('ABC','DE')
paths={
 'reachable':(0,[(0,2),(0,4),(0,5)],3),
 'deadline':(0,[(0,2),(0,4),(0,5)],4),
 'bottleneck':(0,[(0,0),(0,4),(0,5)],3),
 'half':(0,[(F(1,2),F(1,2)),(0,3),(0,5)],F(5,2)),
 'early_empty':(0,[(2,2),(0,4),(0,5)],3),
 'nonmax_witness':(0,[(0,2),(0,4),(0,5)],1),
}
choices=[(F(0),F(0)),(F(0),F(1)),(F(1,2),F(3,2)),(F(1),F(2)),(F(0),F(3))]
goals=[F(0),F(1,2),F(1),F(2),F(3),F(7,2)]
def domain(start,bounds,goal):
    xr=[(F(start),F(start))]
    reason=None
    for k,(l,h) in enumerate(bounds,1):
        prev=xr[-1]
        if prev is None:
            xr.append(None)
            continue
        lo,hi=max(prev[0],F(l)),min(prev[1]+1,F(h))
        if k==len(bounds): lo=max(lo,F(goal)); hi=min(hi,F(goal))
        if lo<=hi: xr.append((lo,hi))
        else:
            xr.append(None)
            reason=k
    if xr[-1] is None: return xr,None,reason
    w=[F(goal)]
    for lo,hi in reversed(xr[:-1]):
        nxt=max(lo,w[-1]-1)
        if nxt>min(hi,w[-1]): raise ValueError('backtrack')
        w.append(nxt)
    return xr,list(reversed(w)),None
def pack(xs):
    return None if xs is None else [str(x) for x in xs]
def cert(k):
    acc=[sum(rows[t][0][j] for t in k) for j in range(3)]
    b=sum(rows[t][1] for t in k)
    if acc!=[0,0,0] or b>=0: raise ValueError('certificate not valid')
    return dict(ids=list(k),weights=['1']*len(k),left=acc,right=b)
def feasible(k,w):
    return all(sum(a*x for a,x in zip(rows[t][0],w))<=rows[t][1] for t in k)
def checks():
    out={}
    for n in range(6):
        for sub in combinations(rows,n):
            k=''.join(sub)
            proof=next((c for c in cores if set(c)<=set(k)),None)
            if proof: out[k]={'witness':None,'certificate':cert(proof)}
            else:
                w=next((r for r in product((0,1),repeat=3) if feasible(k,r)),None)
                if w is None: raise ValueError('expected a finite witness')
                out[k]={'witness':list(w),'certificate':None}
    return out
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    pathcards={}
    for k,p in paths.items():
        rr,w,f=domain(*p)
        pathcards[k]={'intervals':[pack(z) for z in rr],'witness':pack(w),'first_empty':f}
    totals=[0,0,0]
    digest=hashlib.sha256()
    for start,bounds,g in product((F(0),F(1,2),F(1)),product(choices,repeat=3),goals):
        rr,w,f=domain(start,bounds,g)
        totals[0]+=1
        totals[1]+=w is not None
        totals[2]+=f or 0
        digest.update(bytes([f or 0]))
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z059.paper.v1','subsets':checks(),'cores':list(cores),'paths':pathcards,
         'soft':{'sum':'1','sum_examples':[['1','0'],['0','1']], 'max':'1/2','max_point':['1/2','1/2'],
                 'original_feasible':False}, 'grid':totals+[digest.hexdigest()]}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
