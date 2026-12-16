"""DH078: paired comparison on invented paper cards, offline only."""
from collections import Counter
from fractions import Fraction
from itertools import product
import numpy as np


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def index(records, allowed, name):
    out = {}
    for key, value in records:
        check(key not in out, name + ": duplicate")
        check(type(value) is int and value in allowed, name + ": value")
        out[key] = value
    return out


def pair(labels, baseline, candidate):
    fact = index(labels, (0, 1), "label")
    b = index(baseline, range(5), "baseline")
    c = index(candidate, range(5), "candidate")
    check(bool(fact) and fact.keys() == b.keys() == c.keys(), "coverage or revision")
    return tuple((k, (b[k]-4*y)**2-(c[k]-4*y)**2) for k,y in sorted(fact.items()))


def dynamic(ds):
    dist = Counter({0:1})
    for w in map(abs, ds):
        if w == 0:
            continue
        updated = Counter()
        for s, ways in dist.items():
            updated[s+w] += ways
            updated[s-w] += ways
        dist = updated
    return dist


def by_bits(ds):
    # Retain zero-weight columns here, then divide their exact multiplicity.
    width = len(ds)
    check(width <= 12 and sum(map(abs,ds)) < 2**60, "oracle size")
    row_ids = np.arange(1 << width, dtype=np.int64)
    col_ids = np.arange(width, dtype=np.int64)
    mask = (row_ids[:,None] >> col_ids[None,:]) & 1
    signed = 2*mask - 1
    totals = signed @ np.abs(np.asarray(ds,dtype=np.int64))
    values, counts = np.unique(totals, return_counts=True)
    factor = 1 << sum(d == 0 for d in ds)
    check(all(int(c) % factor == 0 for c in counts), "zero factor")
    return Counter({int(v):int(c)//factor for v,c in zip(values,counts)})


def tail(ds, dist):
    t = abs(sum(ds))
    total = sum(dist.values())
    return Fraction(sum(n for s,n in dist.items() if abs(s) >= t), total)


def compare(ds):
    a, b = dynamic(ds), by_bits(ds)
    check(a == b, "two independent histograms")
    check(sum(a.values()) == 1 << sum(v!=0 for v in ds), "histogram mass")
    check(all(a[s] == a[-s] for s in a), "sign symmetry")
    check(max(a) == sum(map(abs,ds)) and min(a) == -max(a), "boundaries")
    check(tail(ds,a) == tail(tuple(-v for v in ds),b), "two-sided sign invariance")
    return a


def rejection(fn, msg):
    try:
        fn()
    except ValueError as problem:
        check(str(problem) == msg, ("wrong rejection", problem))
    else:
        raise ValueError("did not reject: " + msg)


def main():
    keys = tuple((f"card{i}", "v1") for i in range(4))
    y = tuple(zip(keys, (0,0,0,0)))
    b = tuple(zip(keys,(2,2,0,1)))
    c = tuple(zip(keys,(0,0,1,1)))
    p = pair(y,b,c)
    ds = tuple(d for _,d in p)
    check(ds == (4,4,-1,0) and Fraction(sum(ds),16*len(ds)) == Fraction(7,64),
          "hand worked improvement")
    check(pair(y,b,c[::-1]) == p, "reorder is not reassignment")
    fake = tuple(zip(keys,(1,0,0,1)))
    wrong = tuple(d for _,d in pair(y,b,fake))
    check(sum(wrong) == sum(ds) and wrong != ds and dynamic(wrong) != dynamic(ds),
          "identity damage preserves mean")
    check(tuple(d for _,d in pair(y,c,b)) == tuple(-d for d in ds), "swap roles")
    expected = {9:1,7:1,1:2,-1:2,-7:1,-9:1}
    a = compare(ds)
    check(dict(a) == expected and tail(ds,a) == Fraction(1,2), "inclusive hand tail")
    check(Fraction(sum(n for s,n in a.items() if abs(s) > abs(sum(ds))), 8)
          == Fraction(1,4), "strict boundary differs")
    block = (sum(ds),)
    check(tail(block,compare(block)) == 1, "one provenance group")
    check(tail((0,0),compare((0,0))) == 1, "all tied")
    rejection(lambda: pair(y,b,c[:-1]+(c[0],)), "candidate: duplicate")
    rejection(lambda: pair(y,b,c[:-1]+((("card3","v2"),1),)), "coverage or revision")
    rejection(lambda: pair(y,b,c[:-1]+((keys[3],True),)), "candidate: value")
    runs = 0
    for width in range(6):
        for ds0 in product((-4,-1,0,1,4), repeat=width):
            compare(ds0)
            runs += 1
    print(f"paper-only vectors={runs} named=11 paired=7/64 conditional_tail=1/2 grouped_tail=1")


if __name__ == "__main__":
    main()
