"""DH093: matched, wholly fictional paper cards."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import numpy as np

@dataclass(frozen=True)
class Sheet:
    item: str
    version: str
    stratum: str

@dataclass(frozen=True)
class Attempt:
    item: str
    version: str
    method: str
    run: str
    score: int

def check(ok, why):
    if not ok: raise ValueError(why)

def prepare(book, weights, attempts):
    rows={q.item:q for q in book}
    check(bool(book) and len(rows)==len(book),"duplicate or empty object")
    check(set(weights)=={q.stratum for q in book} and all(x>0 for x in weights.values())
          and sum(weights.values())==1,"bad weights")
    ids=set()
    for r in attempts:
        check(r.item in rows and r.version==rows[r.item].version,"different task version")
        check(r.method in ("A","B"),"unknown method")
        rid=(r.item,r.method,r.run)
        check(rid not in ids,"duplicate attempt")
        ids.add(rid)
        check(type(r.score) is int and 0<=r.score<=4,"unknown score")
    return rows

def direct(book, weights, attempts):
    by={q.item:{"A":[],"B":[]} for q in book}
    for r in attempts:
        by[r.item][r.method].append(r.score)
    out={}
    for k, pair in by.items():
        out[k]=tuple(F(sum(z),len(z)) if z else None for z in pair.values())
    counts={h:[0,0] for h in weights}
    lows={h:[] for h in weights}
    highs={h:[] for h in weights}
    diffs={h:[] for h in weights}
    for q in book:
        a,b=out[q.item]
        h=q.stratum
        counts[h][0]+=1
        counts[h][1]+=a is not None and b is not None
        lows[h].append((b if b is not None else 0)-(a if a is not None else 4))
        highs[h].append((b if b is not None else 4)-(a if a is not None else 0))
        if a is not None and b is not None: diffs[h].append(b-a)
    loc={h:(sum(d)/len(d) if d else None) for h,d in diffs.items()}
    lo=sum(weights[h]*F(sum(lows[h]),len(lows[h])) for h in weights)
    hi=sum(weights[h]*F(sum(highs[h]),len(highs[h])) for h in weights)
    return out,{h:tuple(c) for h,c in counts.items()},loc,(lo,hi)

def vector(book, weights, attempts):
    keys={q.item:i for i,q in enumerate(book)}
    bins=np.array([2*keys[r.item]+(r.method=="B") for r in attempts],dtype=np.int64)
    counts=np.bincount(bins,minlength=2*len(book)).reshape(-1,2)
    sums=np.zeros((len(book)*2,),dtype=np.int64)
    np.add.at(sums,bins,np.array([r.score for r in attempts],dtype=np.int64))
    sums=sums.reshape(-1,2)
    averages=[[F(int(s),int(n)) if n else None for n,s in zip(c,v)]
              for c,v in zip(counts,sums)]
    valid=counts>0
    index=np.array([q.stratum for q in book])
    paired=valid.all(axis=1)
    strata={}
    local={}
    lo,hi=F(0),F(0)
    for h,w in weights.items():
        pick=np.flatnonzero(h==index)
        both=np.flatnonzero((h==index)&paired)
        strata[h]=len(pick),len(both)
        local[h]=sum(averages[j][1]-averages[j][0] for j in both)/len(both) if len(both) else None
        for j in pick:
            a,b=averages[j]
            left=(0,4) if not valid[j,0] else (a,a)
            right=(0,4) if not valid[j,1] else (b,b)
            corners=[y-x for x,y in product(left,right)]
            lo+=w*F(min(corners),len(pick))
            hi+=w*F(max(corners),len(pick))
    return {q.item:tuple(x) for q,x in zip(book,averages)},strata,local,(lo,hi)

def compare(book,weights,attempts):
    prepare(book,weights,attempts)
    r=direct(book,weights,attempts)
    check(r==vector(book,weights,attempts),"tabular paths disagree")
    return r

def reject(fn,msg):
    try: fn()
    except ValueError as e: check(str(e)==msg,"wrong failure")
    else: raise ValueError("malformed accepted")

def main():
    book=tuple(Sheet(k,"v1",h) for k,h in zip("abcde","eehhh"))
    w={"e":F(1,2),"h":F(1,2)}
    a=lambda k,m,n,s:Attempt(k,"v1",m,str(n),s)
    data=tuple(a(k,m,1,s) for k,m,s in (
        ("a","A",3),("a","B",2),("b","A",1),("b","B",3),
        ("c","A",2),("c","B",3),("d","A",3),("e","B",1)))
    r=compare(book,w,data)
    check(r[1:]==({"e":(2,2),"h":(3,1)},{"e":F(1,2),"h":1},(F(-7,12),F(3,4))),
          "paper example")
    check(compare(book,w,data+tuple(a("a","A",i,3) for i in range(2,9)))==r,
          "repeats do not buy a new object")
    check(compare(book,w,data[::-1])==r,"attempt order")
    reject(lambda:compare(book,w,data+(data[0],)),"duplicate attempt")
    reject(lambda:compare(book,w,data+(Attempt("d","v2","B","later",3),)),"different task version")
    q=compare(book,w,())
    check(q[2]=={"e":None,"h":None} and q[3]==(-4,4),"no pair no point")
    check(compare(book,w,data[:-1])[3][1] > r[3][1],"known one side tightens")
    tiny=book[:3]
    cases=0
    for z in product((None,0,2,4),repeat=6):
        f=tuple(a(k,m,1,s) for (k,m),s in zip(product("abc","AB"),z) if s is not None)
        compare(tiny,w,f)
        cases+=1
    print(f"paper-only ledgers={cases} named=7")
    print("paired=stratified-easy-1/2 hard-1 full-target=-7/12..3/4")

if __name__=="__main__":
    main()
