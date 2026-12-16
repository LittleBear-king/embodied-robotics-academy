"""DH083: descriptive domain alignment on imaginary exam cards, offline."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import numpy as np


@dataclass(frozen=True)
class Card:
    key: str
    domain: str
    code: str
    layer: str
    raw: int


VERSION = {"A":"right-is-one", "B":"wrong-is-one"}
LAYERS = ("wide","thin","medium")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def validate(a,b):
    need(bool(a) and bool(b), "empty domain")
    seen = set()
    for cat, rows in (("A",a),("B",b)):
        for row in rows:
            need(row.key not in seen, "duplicate card")
            seen.add(row.key)
            need(row.domain == cat and row.code == VERSION[cat], "unsupported semantics")
            need(row.layer in LAYERS and type(row.raw) is int and row.raw in (0,1),
                 "illegible data")


def by_layer(a,b):
    count_a = Counter(r.layer for r in a)
    count_b = Counter(r.layer for r in b)
    hits_a = Counter(r.layer for r in a if r.raw == 1)
    hits_b = Counter(r.layer for r in b if r.raw == 0)
    mean_a = F(sum(hits_a.values()),len(a))
    mean_b = F(sum(hits_b.values()),len(b))
    missing = F(sum(n for z,n in count_b.items() if not count_a[z]),len(b))
    identified = sum((F(n,len(b))*F(hits_a[z],count_a[z])
                      for z,n in count_b.items() if count_a[z]),F(0))
    if missing:
        return mean_a,mean_b,identified,missing,(identified,identified+missing),None,None,None
    mix = identified-mean_a
    condition = sum((F(n,len(b))*(F(hits_b[z],n)-F(hits_a[z],count_a[z]))
                     for z,n in count_b.items()),F(0))
    alpha_sq = sum((F(n,len(b))**2/count_a[z] for z,n in count_b.items()),F(0))
    need(condition+mix == mean_b-mean_a, "decomposition")
    return mean_a,mean_b,identified,missing,(identified,identified),mix,condition,1/alpha_sq


def by_row(a,b):
    ix_a = np.array([LAYERS.index(r.layer) for r in a],dtype=np.int64)
    ix_b = np.array([LAYERS.index(r.layer) for r in b],dtype=np.int64)
    y_a = np.array([r.raw for r in a],dtype=np.int64)
    y_b = 1-np.array([r.raw for r in b],dtype=np.int64)
    f_a = np.bincount(ix_a,minlength=len(LAYERS))
    f_b = np.bincount(ix_b,minlength=len(LAYERS))
    mean_a,mean_b = F(int(y_a.sum()),len(a)),F(int(y_b.sum()),len(b))
    alpha = [F(int(f_b[z]),int(f_a[z])*len(b)) for z in ix_a]
    missing = F(int(np.count_nonzero(f_a[ix_b]==0)),len(b))
    need(sum(alpha)+missing == 1, "mass budget")
    value = sum((w*int(y) for w,y in zip(alpha,y_a)),F(0))
    if missing:
        return mean_a,mean_b,value,missing,(value,value+missing),None,None,None
    mix, condition = value-mean_a, mean_b-value
    eff = 1/sum(w*w for w in alpha)
    return mean_a,mean_b,value,missing,(value,value),mix,condition,eff


def compare(a,b):
    validate(a,b)
    left,right = by_layer(a,b),by_row(a,b)
    need(left == right, "direct strata versus row weighting")
    return left


def make(domain, bins):
    ans = []
    for layer, counts in zip(LAYERS,bins):
        for y,n in enumerate(counts):
            for j in range(n):
                ans.append(Card(f"{domain}-{layer}-{y}-{j}",domain,VERSION[domain],layer,
                                y if domain == "A" else 1-y))
    return ans


def reject(a,b,why):
    try:
        compare(a,b)
    except ValueError as e:
        need(str(e)==why,("different rejection",e))
    else:
        raise ValueError("invalid card accepted")


def main():
    a,b = make("A",((0,2),(7,3))),make("B",((2,8),(2,0)))
    s = compare(a,b)
    need(s == (F(5,12),F(2,3),F(53,60),0,(F(53,60),F(53,60)),F(7,15),F(-13,60),F(20,7)),
         "worked example")
    c = make("B",((2,2),(1,1),(1,1)))
    m = compare(a,c)
    need(m[2:5] == (F(23,40),F(1,4),(F(23,40),F(33,40))) and m[5] is None,
         "unsupported layer is interval")
    need(m[2]/(1-m[3]) == F(23,30),"overlap-only difference in estimand")
    z = compare(a,make("B",((0,0),(0,0),(1,2))))
    need(z[2:5] == (0,1,(0,1)), "disjoint support")
    need(compare(a[::-1],b[::-1]) == s, "row order invariant")
    wrong = Card("B-bad","B",VERSION["A"],"wide",1)
    reject(a,b+[wrong],"unsupported semantics")
    reject(a,b+[b[0]],"duplicate card")
    reject(a,[Card("B-bad","B",VERSION["B"],"wide",True)],"illegible data")
    reject([],b,"empty domain")
    four = tuple(product(range(3),repeat=4))
    cases = partial = 0
    for p,q in product(four,repeat=2):
        if not any(p) or not any(q):
            continue
        target = compare(make("A",(p[:2],p[2:])),make("B",(q[:2],q[2:])))
        cases += 1
        partial += bool(target[3])
    print(f"paper-only cases={cases} partial_support={partial} named=9")
    print("A=5/12 B=2/3 A_std=53/60 mix=7/15 conditional=-13/60 missing_example=23/40..33/40")


if __name__ == "__main__":
    main()
