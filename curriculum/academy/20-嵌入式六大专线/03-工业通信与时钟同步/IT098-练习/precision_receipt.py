from fractions import Fraction as F
from itertools import product

def normalize_span(a,b,bias):
    if bias is None:
        return None
    return b[0]-a[1]+bias[0],b[1]-a[0]+bias[1]

def report(span,step,limit):
    if span is None:
        return "UNPROVEN",None
    lo,hi=span
    rounded=(lo//step*step, -((-hi)//step)*step)
    return ("WITHIN" if hi<=limit else "ABOVE" if lo>limit else "BOUNDARY_UNPROVEN"),rounded

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    a=(100,104)
    b=(111,115)
    eq(normalize_span(a,b,(-2,2)),(5,17))
    eq(normalize_span(a,b,None),None)
    eq(report(None,5,12),("UNPROVEN",None))
    eq(report((5,17),5,12),("BOUNDARY_UNPROVEN",(5,20)))
    eq(report((5,17),5,17),("WITHIN",(5,20)))
    eq(report((5,17),5,4),("ABOVE",(5,20)))
    eq(report((-7,-2),5,-1),("WITHIN",(-10,0)))
    eq(report((-7,-2),5,-2),("WITHIN",(-10,0)))
    eq(report((F(10001,1000),F(10001,1000)),1,10),("ABOVE",(10,11)))
    eq(report((10,10),5,10),("WITHIN",(10,10)))
    eq(normalize_span(a,b,(0,0)),(7,15))
    eq(normalize_span(b,a,(-2,2)),(-17,-5))
    ranges=[(x,y) for x in range(-4,6) for y in range(x,6)]
    n=0
    ticks=tuple(F(x,2) for x in range(-30,31))
    for ends,step,limit in product(ranges,(1,2,3),range(-4,6)):
        points=tuple(x for x in ticks if ends[0]<=x<=ends[1])
        marks=tuple(x for x in range(-15,16) if x%step==0)
        allowed=[x for x in points if x<=limit]
        expect="WITHIN" if allowed==list(points) else "ABOVE" if not allowed else "BOUNDARY_UNPROVEN"
        bounds=max(x for x in marks if x<=min(points)),min(x for x in marks if x>=max(points))
        eq(report(ends,step,limit),(expect,bounds))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent display contrasts")
    print("Exact [5,17]; outward display [5,20]; threshold 17 passes on exact interval; unknown differential bias gives no numeric claim.")

if __name__=="__main__":
    main()
