"""DH089: weighted coverage and paper tally measurement, offline only."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import numpy as np


@dataclass(frozen=True)
class Mark:
    key: str
    row_version: str
    status: str
    lo: int
    hi: int


def check(ok, why):
    if not ok:
        raise ValueError(why)


def index(weights, marks):
    check(bool(weights) and all(type(w) is int and w>0 for w in weights.values()),
          "invalid obligation weights")
    out = {}
    for m in marks:
        check(m.key not in out, "duplicate key")
        check(m.row_version=="v1","unsupported version")
        check(m.status in ("pass","fail","unresolved"), "unknown status")
        check(type(m.lo) is int and type(m.hi) is int and 0<=m.lo<=m.hi,
              "ill-formed tally interval")
        out[m.key] = m
    check(out.keys()==weights.keys(), "obligation mismatch")
    return out


def direct(w, a, b):
    total = sum(w.values())
    def bounds(audit):
        proof = sum(w[k] for k,m in audit.items() if m.status=="pass")
        unresolved = sum(w[k] for k,m in audit.items() if m.status=="unresolved")
        lo = sum(w[k]*m.lo for k,m in audit.items())
        hi = sum(w[k]*m.hi for k,m in audit.items())
        return (F(proof,total),F(proof+unresolved,total)), (F(lo,total),F(hi,total))
    def own(audit):
        ids = [k for k,m in audit.items() if m.status=="pass" and m.lo==m.hi]
        return F(sum(w[k]*audit[k].lo for k in ids),sum(w[k] for k in ids)) if ids else None
    ca,ta = bounds(a)
    cb,tb = bounds(b)
    common0 = [k for k in w if a[k].status==b[k].status=="pass"]
    common = [k for k in common0 if a[k].lo==a[k].hi and b[k].lo==b[k].hi]
    selected = sum(w[k] for k in common)
    diff = F(sum(w[k]*(b[k].lo-a[k].lo) for k in common), selected) if selected else None
    return (ca,cb,ta,tb,own(a),own(b),F(sum(w[k] for k in common0),total),
            F(selected,total),diff,(cb[0]-ca[1],cb[1]-ca[0]),(tb[0]-ta[1],tb[1]-ta[0]))


def vertices(w, a, b):
    keys = tuple(sorted(w))
    masses = np.array([w[k] for k in keys],dtype=np.int64)
    total = int(masses.sum())
    n = len(keys)
    check(n<=12 and total*max(max(x.hi for x in a.values()),
                              max(x.hi for x in b.values()))<2**60,
          "too many endpoint worlds")
    choose = (np.arange(1<<n,dtype=np.int64)[:,None] >>
              np.arange(n,dtype=np.int64)[None,:]) & 1

    def extract(audit):
        m = [audit[k] for k in keys]
        status = np.array([x.status for x in m])
        lo = np.array([x.lo for x in m],dtype=np.int64)
        hi = np.array([x.hi for x in m],dtype=np.int64)
        count_worlds = np.where(status=="unresolved",choose,status=="pass") @ masses
        tally_worlds = np.where(choose,hi,lo) @ masses
        own = (status=="pass") & (lo==hi)
        own_total = int(masses[own].sum())
        own_avg = F(int(lo[own] @ masses[own]),own_total) if own_total else None
        cv = (F(int(count_worlds.min()),total),F(int(count_worlds.max()),total))
        tv = (F(int(tally_worlds.min()),total),F(int(tally_worlds.max()),total))
        return cv,tv,lo,status=="pass",own,own_avg

    ca,ta,cost_a,pass_a,precise_a,own_a = extract(a)
    cb,tb,cost_b,pass_b,precise_b,own_b = extract(b)
    weight_intersection = int(masses[pass_a & pass_b].sum())
    common = precise_a & precise_b
    exact = int(masses[common].sum())
    paired = F(int((cost_b-cost_a)[common] @ masses[common]),exact) if exact else None
    # Form every combination of interval extremizers at the two ends.
    dc = tuple(y-x for y,x in product(cb,ca))
    dt = tuple(y-x for y,x in product(tb,ta))
    return (ca,cb,ta,tb,own_a,own_b,F(weight_intersection,total),F(exact,total),
            paired,(min(dc),max(dc)),(min(dt),max(dt)))


def compare(w,a,b):
    x,y = index(w,a),index(w,b)
    lhs,rhs = direct(w,x,y),vertices(w,x,y)
    check(lhs==rhs,"direct bounds differ from possible worlds")
    return lhs


def make(data):
    return tuple(Mark(str(i),"v1",*fields) for i,fields in enumerate(data))


def reject(fn,msg):
    try:
        fn()
    except ValueError as e:
        check(str(e)==msg,("unanticipated failure",e))
    else:
        raise ValueError("invalid evidence accepted")


def main():
    p,f,u = "pass","fail","unresolved"
    weights = dict(zip(map(str,range(6)),(1,1,2,2,1,1)))
    a = make(((p,2,2),(p,3,3),(f,4,4),(u,0,12),(u,0,6),(f,3,3)))
    b = make(((p,1,1),(p,2,2),(p,8,8),(p,10,10),(f,6,6),(u,0,8)))
    r = compare(weights,a,b)
    check(r[:4]==((F(1,4),F(5,8)),(F(3,4),F(7,8)),(F(2),F(23,4)),(F(45,8),F(53,8))),
          "known counts and missing bounds")
    check(r[4:9]==(F(5,2),F(13,2),F(1,4),F(1,4),F(-1)),"different subset reverses ranking")
    check(r[9:]==((F(1,8),F(5,8)),(F(-1,8),F(37,8))),"opposite endpoints")
    check(compare(weights,a[::-1],b[::-1])==r,"same ids different row order")
    w1 = {"0":1}
    no_exact = compare(w1,make(((p,0,5),)),make(((p,2,2),)))
    check(no_exact[6:9]==(1,0,None),"known pass with unavailable tally")
    no_common = compare(w1,make(((f,3,3),)),make(((u,0,5),)))
    check(no_common[2]==(3,3) and no_common[6:9]==(0,0,None),"failure has expense")
    reject(lambda: compare(weights,a[:-1],b),"obligation mismatch")
    reject(lambda: compare(weights,a+(a[0],),b),"duplicate key")
    reject(lambda: compare(w1,(Mark("0","v2",p,1,1),),make(((p,1,1),))),"unsupported version")
    reject(lambda: compare(w1,make(((u,5,0),)),make(((p,1,1),))),"ill-formed tally interval")
    reject(lambda: compare({},(),()),"invalid obligation weights")
    options = tuple((k,l,h) for k,(l,h) in product((p,f,u),((0,0),(2,2),(0,4))))
    fixed = make(((p,1,1),(f,4,4),(u,0,3)))
    cases = 0
    for rank in product((1,2),repeat=3):
        frozen = dict(zip(map(str,range(3)),rank))
        for q in product(options,repeat=3):
            compare(frozen,make(q),fixed)
            cases += 1
    print(f"paper-only cases={cases} named=11")
    print("coverage-A=1/4..5/8 coverage-B=3/4..7/8 common-paired-delta=-1 global-delta=-1/8..37/8")


if __name__ == "__main__":
    main()
