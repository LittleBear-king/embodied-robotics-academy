from fractions import Fraction as F
from itertools import combinations, product
from collections import Counter


def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")


def fit(left, right):
    x,y = left
    X,Y = right
    if X == x:
        raise ValueError("coincident anchor x")
    a = F(Y-y)/F(X-x)
    if a <= 0:
        raise ValueError("nonpositive paper scale")
    return a, y-a*x


def direct(left, right, x):
    x0,y0 = left
    x1,y1 = right
    u = F(x-x0)/F(x1-x0)
    return (1-u)*y0+u*y1


def inverse(a,b,y):
    return F(y-b)/a


def differences(x,y):
    return y[0]-x[1], y[1]-x[0]


def relation(domain, limit):
    lo,hi = domain
    if -limit <= lo and hi <= limit:
        return "all"
    if hi < -limit or limit < lo:
        return "none"
    return "some"


def joined(left, right, a, b):
    lc = Counter(k for k,v in left)
    rc = Counter(k for k,v in right)
    def unique(rows, counts):
        return {k:v for k,v in rows if counts[k] == 1}
    L,R = unique(left,lc),unique(right,rc)
    matched = tuple((k,R[k]-(a*L[k]+b)) for k in sorted(L.keys() & R.keys()))
    return (matched, tuple(sorted(lc.keys()-rc.keys())), tuple(sorted(rc.keys()-lc.keys())),
            tuple(sorted(k for k in lc.keys() | rc.keys() if lc[k] > 1 or rc[k] > 1)))


def main():
    anchors = ((0,9),(6,18))
    a,b = fit(*anchors)
    check("named calibration", (a,b), (F(3,2),9))
    check("independent holdout", a*8+b, 21)
    check("card directly backward", inverse(a,b,12), 2)
    check("integer display is fractional in other print scale", inverse(a,b,10), F(2,3))
    check("named difference", a*(8-4), 6)
    check("wrong difference mutation", a*(8-4)+b, 15)
    wrong_b = 10
    check("wrong affine pair passes cycle", inverse(a,wrong_b,a*4+wrong_b), 4)
    check("frozen origin exposes shared wrong intercept", a*0+wrong_b, 10)
    for p,q,reason in (
        ((2,12),(2,13),"coincident anchor x"), ((2,12),(6,8),"nonpositive paper scale")
    ):
        try:
            fit(p,q)
        except ValueError as exc:
            check("precise anchor rejection", str(exc), reason)
        else:
            raise ValueError("bad anchor was accepted")
    L = (("1",4),("2",8),("3",2))
    R = (("3",12),("1",15),("2",21))
    joined_expected = ((('1',0),('2',0),('3',0)),(),(),())
    check("named join", joined(L,R,a,b), joined_expected)
    check("storage permutation", joined(L,R[::-1],a,b), joined_expected)
    R2 = (("3",12),("1",15),("4",21))
    check("same number wrong identity", joined(L,R2,a,b), ((('1',0),('3',0)),('2',),('4',),()))
    check("duplicate blocks one comparison", joined(L,R+(("2",21),),a,b),
          ((('1',0),('3',0)),(),(),('2',)))
    n = 0
    for (x0,x1),(y0,y1) in product(combinations((-2,0,3,6),2),
                                    combinations((4,9,15,22),2)):
        p,q = (x0,y0),(x1,y1)
        a,b = fit(p,q)
        for x in (-3,0,F(1,2),4,8):
            result = direct(p,q,x)
            check("independent fitting and interpolation", a*x+b, result)
            check("exact return within rational domain", inverse(a,b,result), x)
            n += 1
    options = ((-1,-1),(-1,2),(0,1),(2,4),(3,5),(6,7))
    for x,y in product(options,repeat=2):
        corners = tuple(v-u for u,v in product(x,y))
        check("independent difference range", differences(x,y), (min(corners),max(corners)))
    check("all", relation(differences((2,4),(3,5)),3), "all")
    check("some", relation(differences((2,4),(3,5)),1), "some")
    check("none", relation(differences((2,4),(6,7)),1), "none")
    check("touch is allowed under closed comparison", relation((1,2),1), "some")
    print("HM046 offline paper catalog alignment PASS")
    print(f"anchor_pairs=36; exact_queries={n}; independent_interval_pairs={len(options)**2}")
    print("holdout, key mismatch, duplicate, rational grid and wrong intercept witnesses PASS")


if __name__ == "__main__":
    main()
