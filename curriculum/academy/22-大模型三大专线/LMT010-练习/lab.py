"""Independent sweep oracle and first-divergence harness; no dependencies."""
from collections import Counter
from fractions import Fraction as F
from itertools import zip_longest
import json

# Items are (source, original position, numeric toy target, eligible).
STREAM = (
 (("A",1,1,True),("A",2,4,True),("A",3,9,False)),
 (("B",1,6,True),("B",1,6,True),("B",2,5,False)),
 (("C",0,3,False),),
 (("D",1,3,True),),
 (("E",1,5,True),("E",2,1,True)),
)
LR=F(1,4)

def oracle(stream):
    w=F(0); updates=0; out=[]
    for items in stream:
        live={}
        for d,p,y,ok in items:
            if ok:
                key=(d,p)
                if key in live and live[key]!=F(y): raise ValueError("conflicting owner targets")
                live[key]=F(y)
        n=len(live); avg=None if not n else w-sum(live.values())/n
        nxt=w if avg is None else w-LR*avg
        updates+=int(n>0)
        out.append((sorted(live),n,w,avg,nxt,updates)); w=nxt
    return out

def implementation(stream,fault=None):
    w=F(0); updates=0; out=[]
    for items in stream:
        counts=Counter(); terms=[]
        for d,p,y,ok in items:
            if not ok and fault!="mask": continue
            k=(d,p)
            if counts[k] and fault!="duplicate": continue
            counts[k]+=1; terms.append(w-F(y))
        n=len(terms); denom=len(items) if fault=="denominator" else n
        avg=sum(terms,F(0))/denom if n else F(0) if fault=="empty-step" else None
        nxt=w if avg is None else w-LR*avg
        updates+=int(avg is not None)
        out.append((sorted(counts.elements()),n,w,avg,nxt,updates)); w=nxt
    return out

FIELDS=("keys","count","before","gradient","after","updates")
def first_diff(ref,got):
    for i,(a,b) in enumerate(zip_longest(ref,got)):
        if a is None or b is None: return dict(window=i,field="trace_length")
        for field,x,y in zip(FIELDS,a,b):
            if x!=y: return dict(window=i,field=field,expected=str(x),actual=str(y))
    return None

if __name__=="__main__":
    ref=oracle(STREAM)
    print(json.dumps({"baseline":first_diff(ref,implementation(STREAM)),
        **{k:first_diff(ref,implementation(STREAM,k)) for k in
           ("mask","duplicate","denominator","empty-step")}},indent=2))
