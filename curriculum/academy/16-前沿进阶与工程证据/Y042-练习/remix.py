from fractions import Fraction as F
from itertools import product

def ranges(cap):
    return product(*(range(k+1) for k in cap))

def enumerate_rows(a, b, ra, rb):
    return {(tuple(x+y for x,y in zip(u,v)),u,v)
            for u in ranges(a) if sum(u)==ra
            for v in ranges(b) if sum(v)==rb}

def column_witness(a,b,ra,rb,t):
    if any(x<0 for x in t) or sum(t)!=ra+rb:
        return False
    lo=tuple(max(0,n-c) for n,c in zip(t,b))
    hi=tuple(min(n,c) for n,c in zip(t,a))
    return all(l<=h for l,h in zip(lo,hi)) and sum(lo)<=ra<=sum(hi)

def delta(t,w):
    return sum(abs(x-y) for x,y in zip(t,w))

def mean(weights, loss):
    return F(sum(x*y for x,y in zip(weights,loss)),sum(weights))

def require(ok, why):
    if not ok:
        raise SystemExit(why)

def main():
    cap=((5,3,2),(5,4,0))
    rows=enumerate_rows(*cap,6,6)
    feasible=(5,5,2)
    missing=(4,4,4)
    require(column_witness(*cap,6,6,feasible), "feasible anchor")
    require(not column_witness(*cap,6,6,missing), "cap anchor")
    require((feasible,(2,2,2),(3,3,0)) in rows, "manual allocation")
    closest=min((delta(t,missing),t,a,b) for t,a,b in rows)
    require(closest==(4,(4,6,2),(1,3,2),(3,3,0)), f"closest {closest}")
    p,q=(1,2,6),(3,3,2)
    results=tuple(tuple(mean(w,l) for l in (p,q)) for w in ((6,3,1),(1,1,1)))
    require(results==((F(9,5),F(29,10)),(F(3),F(8,3))), "fixed losses")
    total=0
    for c in product(range(3),repeat=6):
        a,b=c[:3],c[3:]
        for ra,rb in product(range(4),repeat=2):
            attainable={t for t,u,v in enumerate_rows(a,b,ra,rb)}
            for x in range(ra+rb+1):
                for y in range(ra+rb-x+1):
                    t=(x,y,ra+rb-x-y)
                    require((t in attainable)==column_witness(a,b,ra,rb,t),
                            f"disagreement {c} {ra} {rb} {t}")
                    total+=1
    print("feasible",feasible,"witness",(2,2,2),(3,3,0))
    print("infeasible",missing,"shortfall",2,"closest",closest)
    print("fixed-loss archive",*results[0],"macro",*results[1])
    print("independent integer cross-check",total)
if __name__=="__main__":
    main()
