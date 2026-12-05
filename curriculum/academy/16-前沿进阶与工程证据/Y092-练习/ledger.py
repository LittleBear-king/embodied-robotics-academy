"""Inert paper clocks; no clock, network, file, model or device read."""
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def bounds(a,b,k):
    return b[0]+k[0]-a[1],b[1]+k[1]-a[0]

def outcomes(a,b,k,g):
    def points(iv):
        return range(iv[0],iv[1]+1)
    return {(yb+offset+common)-(xa+common)
            for xa,yb,offset,common in product(*(points(z) for z in (a,b,k,g)))}

def decision(iv,w):
    x,y=iv
    if x>=-w and y<=w:
        return "all"
    if y< -w or x>w:
        return "none"
    return "mixed"

def qualify(a,b,bridge):
    return (a,b,bridge)==(("S","A","sense"),("S","B","sense"),("A","B","S"))

def main():
    a=(11,13); b=(26,28); k=(-14,-12); g=(-3,3)
    ans=bounds(a,b,k)
    must(ans==(-1,5) and decision(ans,2)=="mixed","paper")
    outer=(ans[0]+g[0]-g[1],ans[1]+g[1]-g[0])
    must(outer==(-7,11),"outer")
    small=tuple((a,b) for a,b in product(range(-1,3),repeat=2) if a<=b)
    n=0
    for x,y,d in product(small,repeat=3):
        vals=outcomes(x,y,d,(-2,2))
        iv=bounds(x,y,d)
        must(iv==(min(vals),max(vals)),(x,y,d))
        for w in range(4):
            flags={abs(i)<=w for i in vals}
            kind="all" if flags=={True} else "none" if flags=={False} else "mixed"
            must(decision(iv,w)==kind,(x,y,d,w,vals))
            n+=1
    exact=(("S","A","sense"),("S","B","sense"),("A","B","S"))
    must(qualify(*exact),"identity")
    negatives=0
    for i,(row,bad) in enumerate(zip(exact,(("T","X","receive"),("T","A","receive"),("B","A","T")))):
        for j in range(3):
            x=list(exact); x[i]=row[:j]+(bad[j],)+row[j+1:]
            must(not qualify(*x),x)
            negatives+=1
    print("signed_lag=[-1,5] incorrectly_independent_outer=[-7,11] tolerance_2=mixed")
    print(f"independent_world_checks={n} identity_negatives={negatives}")

if __name__=="__main__":
    main()
