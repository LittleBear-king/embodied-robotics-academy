from fractions import Fraction as F

def summary(n, k, gains):
    if not 0 <= k <= n or len(gains) != k:
        raise ValueError("invalid counts")
    if not n:
        return None, None, None
    if None in gains:
        return F(k,n), None, None
    total = sum(gains)
    return F(k,n), F(total,k) if k else None, F(total,n)

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

a = summary(8,2,(5,5))
b = summary(8,6,(1,1,1,1,1,1))
c = summary(8,4,(3,0,-1,2))
check("sparse", a, (F(1,4),5,F(5,4)))
check("broad", b, (F(3,4),1,F(3,4)))
check("more-use-not-more-gain", b[0]>a[0] and b[2]<a[2], True)
check("mixed", c, (F(1,2),1,F(1,2)))
check("unknown", summary(8,4,(3,None,-1,2)), (F(1,2),None,None))
check("no-use", summary(8,0,()), (F(0),None,F(0)))
check("empty-frame", summary(0,0,()), (None,None,None))
check("factorization", c[0]*c[1], c[2])
try:
    summary(2,3,(1,1,1))
except ValueError:
    print("impossible counts rejected")
else:
    raise RuntimeError("impossible counts accepted")
