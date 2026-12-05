"""Synthetic inert tokens, no file, network, model or device input."""
from itertools import product
from fractions import Fraction as F


def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def pair(a,b,cut):
    if cut in ("t","x"):
        return cut
    if cut=="?" or a is None or b is None:
        return "unknown"
    return "linked" if a[0]==b[0] else "epoch"

def wall(cells,cuts):
    return tuple(pair(a,b,k) for a,b,k in zip(cells,cells[1:],cuts))

def oracle(cells,cuts):
    pools={k for k in range(len(cells)-1)}
    t={k for k in pools if cuts[k]=="t"}
    x={k for k in pools if cuts[k]=="x"}
    known={k for k in pools-t-x if cuts[k]=="." and all(cells[k:k+2])}
    linked=set()
    # Group positions by era independently, then look for consecutive members.
    for era in range(2):
        positions=[i for i,v in enumerate(cells) if v and v[0]==era]
        linked.update(i for i,j in zip(positions,positions[1:]) if j-i==1 and i in known)
    return tuple(next(s for s,G in (("t",t),("x",x),("linked",linked),("epoch",known-linked),("unknown",pools-t-x-known)) if i in G) for i in range(len(cuts)))

def outcome(r,g,v,witness):
    if witness=="t":
        return r
    if witness in ("x","linked") and v is not None:
        return r+g*v
    return None

def main():
    cells=((0,5),(0,7),None,(0,7),(1,7),(1,9),(1,11))
    cuts=(".",".",".",".",".","t")
    seq=wall(cells,cuts)
    must(seq==("linked","unknown","unknown","epoch","linked","t"),seq)
    must(outcome(F(1),F(1,2),F(6),"x")==4,"cut successor")
    must(outcome(F(1),F(1,2),F(6),"t")==1,"terminal")
    must(outcome(F(1),F(1,2),None,"x") is None,"missing")
    must(outcome(F(1),F(1,2),F(6),"epoch") is None,"new era")
    n=0
    for trail in product((None,(0,0),(0,1),(1,0),(1,1)),repeat=4):
        for boundaries in product((".","t","x","?"),repeat=3):
            g=wall(trail,boundaries)
            must(g==oracle(trail,boundaries),(trail,boundaries,g))
            flipped=tuple((1-v[0],v[1]+20) if v else None for v in trail)
            must(wall(flipped,boundaries)==g,"renaming")
            n+=1
    print("edges="+",".join(seq))
    print("terminal=1 truncation_known=4 missing_or_epoch=unknown")
    print(f"independent_trails={n}")

if __name__=="__main__":
    main()
