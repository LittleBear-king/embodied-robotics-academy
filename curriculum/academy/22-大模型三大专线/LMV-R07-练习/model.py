from fractions import Fraction as F

def fit(w,h,vw,vh,a,b):
    if not all(1 <= x <= 1000 for x in (w,h,vw,vh)):
        return "SIZE"
    if a not in (0,1,2) or b not in (0,1,2):
        return "ALIGN"
    s = min(F(vw,w),F(vh,h))
    rw,rh = s*w,s*h
    x,y = (vw-rw)*a/2,(vh-rh)*b/2
    return ",".join(f"{q.numerator}/{q.denominator}" for q in (s,rw,rh,x,y))

cases = (
    ((4,2,8,4,1,1),"2/1,8/1,4/1,0/1,0/1"),
    ((4,2,8,8,1,1),"2/1,8/1,4/1,0/1,2/1"),
    ((4,2,8,8,1,2),"2/1,8/1,4/1,0/1,4/1"),
    ((4,2,8,8,1,0),"2/1,8/1,4/1,0/1,0/1"),
    ((3,5,8,6,1,1),"6/5,18/5,6/1,11/5,0/1"),
    ((3,5,8,6,2,1),"6/5,18/5,6/1,22/5,0/1"),
    ((6,3,5,8,1,1),"5/6,5/1,5/2,0/1,11/4"),
    ((999,1000,1000,999,1,1),"999/1000,998001/1000,999/1,1999/2000,0/1"),
    ((0,3,5,8,4,1),"SIZE"),
    ((6,3,5,8,4,1),"ALIGN"),
    ((6,3,1001,8,1,1),"SIZE"),
)
for i,(args,want) in enumerate(cases,1):
    got = fit(*args)
    if got != want:
        raise SystemExit(f"{i}: {got} != {want}")
    print(f"{i:02d} {got}")
