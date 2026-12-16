from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb


def checked(n, a, b):
    if any(type(x) is not int for x in (n,a,b)) or n < 0 or not 0 <= a <= n or not 0 <= b <= n:
        raise ValueError("invalid classroom margins")


def enumerate_rows(n, a, b):
    checked(n,a,b)
    permitted = set(range(a))
    return Counter(len(permitted.intersection(c)) for c in combinations(range(n),b))


def count_formula(n, a, b):
    checked(n,a,b)
    return Counter({j: comb(a,j)*comb(n-a,b-j)
                    for j in range(max(0,a+b-n),min(a,b)+1)})


def tail(hist, t):
    return Fraction(sum(v for k,v in hist.items() if k>=t), sum(hist.values()))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def main():
    tests = 0
    for n in range(9):
        for a in range(n+1):
            for b in range(n+1):
                h = enumerate_rows(n,a,b)
                require(h == count_formula(n,a,b), "exact count")
                swapped = count_formula(n,b,a)
                require({k: Fraction(v, comb(n,b)) for k,v in h.items()} ==
                        {k: Fraction(v, comb(n,a)) for k,v in swapped.items()}, "normalized swap")
                require(sum(h.values()) == comb(n,b), "normalization")
                if n:
                    moment = Fraction(sum(k*v for k,v in h.items()),sum(h.values()))
                    require(moment == Fraction(a*b,n), "first moment")
                tests += 1
    h = count_formula(6,2,3)
    require(h == {0:4,1:12,2:4} and tail(h,2) == Fraction(1,5), "worked tail")
    require(count_formula(0,0,0) == {0:1}, "empty population")
    require(count_formula(5,5,2) == {2:10}, "complete star row")
    require(count_formula(6,4,4) == {2:6,3:8,4:1}, "nonzero lower")
    for bad in [(-1,0,0),(3,4,1),(3,1,-1),(True,0,0)]:
        for f in (enumerate_rows,count_formula):
            try:
                f(*bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid margin")
    print(f"PSE072 fictional margin tables={tests} max row length=8")
    print("worked=4 malformed=4 exact classroom upper tail=1/5")


if __name__ == "__main__":
    main()
