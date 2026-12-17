"""Invented bench cards. Every recorded value is an exact rational."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product

def mid_sorted(xs):
    a=sorted(xs)
    n=len(a)
    return (a[(n-1)//2]+a[n//2])/2

def stats_sort(xs):
    c=mid_sorted(xs)
    return (max(xs)-min(xs),c,mid_sorted(abs(x-c) for x in xs))

def stats_count(xs):
    def rank(h,i):
        count=0
        for key in sorted(h):
            count+=h[key]
            if count>i:
                return key
        raise ValueError("rank outside sample")
    histogram=Counter(xs)
    n=len(xs)
    def center(h):
        return (rank(h,(n-1)//2)+rank(h,n//2))/2
    c=center(histogram)
    dev=Counter()
    for val,freq in histogram.items():
        dev[abs(val-c)]+=freq
    return (rank(histogram,n-1)-rank(histogram,0),c,center(dev))

def review(rows, stat):
    expected=set(product(("A","B"),("L","R"),range(3)))
    keyed={}
    for lot,reader,fit,x in rows:
        k=(lot,reader,fit)
        if type(fit) is not int or k not in expected or k in keyed or type(x) is not Q:
            raise ValueError("inadmissible row")
        keyed[k]=x
    if set(keyed)!=expected:
        raise ValueError("missing cell or fit")
    groups=tuple(stat([keyed[a,b,i] for i in range(3)])
                 for a,b in product(("A","B"),("L","R")))
    drifts=tuple(groups[i+1][1]-groups[i][1] for i in (0,2))
    local=all(r<=Q(2) and m<=Q(1) for r,_,m in groups)
    cross=all(abs(v)<=Q(1) for v in drifts)
    return groups,drifts,local,cross

def main():
    count=0
    vals=tuple(map(Q,("-2","-1/2","0","1/2","2")))
    for n in range(1,6):
        for a in product(vals,repeat=n):
            if stats_sort(a)!=stats_count(a):
                raise RuntimeError("rank audit mismatch")
            count+=1
    keys=list(product(("A","B"),("L","R"),range(3)))
    rows=[(*k,Q(int(k[1]=="R")*(2 if k[0]=="A" else -2))) for k in keys]
    a=review(rows,stats_sort)
    if a!=review(reversed(rows),stats_count) or a[1:]!=((Q(2),Q(-2)),True,False):
        raise RuntimeError("crossed disagreement lost")
    if stats_sort(tuple(map(Q,(0,0,8))))!=(Q(8),Q(0),Q(0)):
        raise RuntimeError("rare excursion lost")
    for bad in (rows[:-1],rows+[rows[0]],rows[:-1]+[("A","Z",0,Q(0))],
                rows[:-1]+[(*keys[-1],0.0)]):
        try:
            review(bad,stats_sort)
        except ValueError:
            pass
        else:
            raise RuntimeError("incomplete or conflicting sheet accepted")
    print("exact finite specimens:",count)
    print("crossed reader drifts:",*[str(v) for v in a[1]])
    print("local and cross gates:",a[2],a[3])
    print("rare excursion and all four schema rejections passed")

if __name__=="__main__":
    main()
