from fractions import Fraction as Q
from itertools import product

BANK=("AAB","ABA","BAA")
WORDS=tuple("".join(t) for t in product("AB",repeat=3))

def cost(c,w):
    return Q(sum(n*sum(x!=y for x,y in zip(c,r)) for n,r in zip(w,BANK)),sum(w))

def expanded(c,w):
    refs=tuple(r for n,r in zip(w,BANK) for _ in range(n))
    return Q(sum(len(set(enumerate(c))-set(enumerate(r))) for r in refs),len(refs))

def marginal(w):
    return "".join("A" if sum(n for n,r in zip(w,BANK) if r[j]=="A")*2>=sum(w)
                   else "B" for j in range(3))

def candidate(row,at,cut,epoch,version,take):
    start,ready,e,v,last,seq=row
    i=at-start
    if ready>cut or e!=epoch or v!=version or i<0 or at>last:
        return None
    k=min(take,len(seq)-i,last-at+1)
    return seq[i:i+k] if k>0 else None

def calendar(row,at,cut,epoch,version,take):
    start,ready,e,v,last,seq=row
    if (ready<=cut and e==epoch and v==version) is False:
        return None
    slots={t:a for t,a in enumerate(seq,start) if t<=last}
    out=""
    for t in range(at,at+take):
        if t not in slots:
            break
        out+=slots[t]
    return out or None

def need(got,want):
    if got!=want:
        raise SystemExit(f"{got!r} != {want!r}")

def main():
    w=(1,1,1)
    need(marginal(w),"AAA")
    need((marginal(w) in BANK,cost("AAA",w),cost("AAB",w)),(False,1,Q(4,3)))
    need(tuple(c for c in BANK if cost(c,w)==min(cost(d,w) for d in BANK)),BANK)
    row=(4,4,1,2,5,"ABA")
    need(candidate(row,4,4,1,2,3),"AB")
    need(candidate(row,5,5,1,2,3),"B")
    need(candidate(row,6,6,1,2,1),None)
    need(candidate(row,4,3,1,2,1),None)
    need(candidate(row,4,4,0,2,1),None)
    need(candidate(row,4,4,1,1,1),None)
    n=0
    for w in product(range(3),repeat=3):
        if sum(w):
            for s in WORDS:
                need(cost(s,w),expanded(s,w))
                n+=1
    m=0
    for start,a,at,cut,e,v,expiry,length,take in product(range(4),range(4),range(6),range(5),
                                                        (0,1),(1,2),range(5),range(1,4),range(1,5)):
        row=(start,a,1,2,expiry,"ABA"[:length])
        args=(row,at,cut,e,v,take)
        need(candidate(*args),calendar(*args))
        m+=1
    need((n,m),(208,115200))
    print("9 anchors; 208 costs + 115200 prefix cases: weighted Hamming and independent time calendar")
    print("per-position AAA is outside support; legal blocks cost 4/3, unrestricted AAA costs 1; no real action")

if __name__=="__main__":
    main()
