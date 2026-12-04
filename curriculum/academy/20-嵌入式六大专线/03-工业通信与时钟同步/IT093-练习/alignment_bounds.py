from fractions import Fraction as F
from itertools import product

def offset(row):
    x,p,y=row
    if x>y:
        raise ValueError("reversed bracket")
    return (x-p,y-p)

def project(row,target,ppm):
    lo,hi=offset(row)
    guard=F(abs(target-row[1])*ppm,10**6)
    return lo-guard,hi+guard

def intersect(items):
    lo=max(x for x,y in items)
    hi=min(y for x,y in items)
    return (lo,hi) if lo<=hi else None

def compare(action, image, tolerance):
    if action is None or image is None:
        return "UNPROVEN", None
    lo,hi=image[0]-action[1],image[1]-action[0]
    if lo>=-tolerance and hi<=tolerance:
        return "WITHIN", (lo,hi)
    if lo>tolerance or hi< -tolerance:
        return "OUTSIDE", (lo,hi)
    return "UNCERTAIN", (lo,hi)

def eq(x,y):
    if x!=y:
        raise AssertionError((x,y))

def main():
    rows=((11030,10000,11170),(21070,20000,21130),(31155,30000,31165))
    base=[offset(r) for r in rows]
    guards=[project(r,30000,100) for r in rows]
    eq(base,[(1030,1170),(1070,1130),(1155,1165)])
    eq(guards,[(1028,1172),(1069,1131),(1155,1165)])
    eq(intersect(guards),None)
    eq(intersect(guards[:2]),(1069,1131))
    compatible=intersect(guards[:2]+[project((31100,30000,31110),30000,100)])
    eq(compatible,(1100,1110))
    eq(intersect([(1,2),(2,3)]),(2,2))
    eq(project((10,5,12),6,100),(F(49999,10000),F(70001,10000)))
    eq(compare((31100,31110),(31127,31135),35),("WITHIN",(17,35)))
    eq(compare((31100,31110),(31127,31135),34),("UNCERTAIN",(17,35)))
    eq(compare((31100,31110),(31127,31135),16),("OUTSIDE",(17,35)))
    eq(compare((31127,31135),(31100,31110),17),("UNCERTAIN",(-35,-17)))
    eq(compare(None,(31127,31135),35),("UNPROVEN",None))
    intervals=[(x,y) for x in range(-3,5) for y in range(x,5)]
    n=0
    for a,b,t in product(intervals,intervals,range(6)):
        possible={j-i for i in range(a[0],a[1]+1) for j in range(b[0],b[1]+1)}
        inside={d for d in possible if abs(d)<=t}
        code="WITHIN" if inside==possible else "OUTSIDE" if not inside else "UNCERTAIN"
        eq(compare(a,b,t),(code,(min(possible),max(possible))))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent alignment contrasts")
    print("Conflict at PHC 30000: [1028,1172], [1069,1131], [1155,1165]")
    print("Replaced teaching row: offset [1100,1110]; image-action [17,35]; tolerance 35/34/16 -> within/uncertain/outside")

if __name__=="__main__":
    main()
