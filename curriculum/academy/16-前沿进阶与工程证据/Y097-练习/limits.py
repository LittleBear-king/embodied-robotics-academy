"""Finite fictitious reference cards. No hardware, clock, network or outside input."""
from fractions import Fraction as F
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def endpoints(rows):
    total=sum(w for w,p,y in rows)
    seen=sum(w for w,p,y in rows if y is not None and p!=y)
    hidden=sum(w for w,p,y in rows if y is None)
    return F(seen,total),F(seen+hidden,total)

def enumerate_worlds(rows):
    blanks=sum(y is None for _,_,y in rows)
    total=sum(w for w,p,y in rows)
    out=[]
    for bits in product((0,1),repeat=blanks):
        it=iter(bits)
        filled=[(w,p,next(it) if y is None else y) for w,p,y in rows]
        out.append(F(sum(w for w,p,y in filled if p!=y),total))
    return set(out)

def decision(iv,ceiling):
    if iv[1]<=ceiling:
        return "all-meet"
    if iv[0]>ceiling:
        return "none-meet"
    return "both"

def main():
    rows=((1,0,0),(1,0,0),(1,1,1),(1,1,0),(2,0,None),(3,1,None))
    iv=endpoints(rows)
    must(iv==(F(1,9),F(2,3)) and decision(iv,F(1,4))=="both",iv)
    must(enumerate_worlds(rows)=={F(i,9) for i in (1,3,4,6)},"discrete support")
    n=0
    alphabet=tuple(product((1,2),(0,1),(0,1,None)))
    for r in product(alphabet,repeat=4):
        s=enumerate_worlds(r)
        v=endpoints(r)
        must(v==(min(s),max(s)),r)
        for k in (F(0),F(1,4),F(1,2),F(1)):
            passed={x<=k for x in s}
            expected="all-meet" if passed=={True} else "none-meet" if passed=={False} else "both"
            must(decision(v,k)==expected,(r,k))
        n+=1
    print("observed_error=1/4 target_error=[1/9,2/3] ceiling_1/4=both")
    print(f"independent_paper_tables={n}")

if __name__=="__main__":
    main()
