from fractions import Fraction as F
from itertools import product

BASE = {"A":(2,2,4), "B":(10,-2,4)}
def invert(width,spec):
    origin,gain,maxq=spec
    if not gain:
        return "undefined", None
    q=(F(width)-origin)/gain
    if q<0 or q>maxq:
        return "outside",None
    if q.denominator!=1:
        return "off-grid",None
    return "represented",q.numerator

def witness(width,spec):
    o,g,q=spec
    available={o+i*g:i for i in range(q+1)}
    if not g: return "undefined",None
    if width in available: return "represented",available[width]
    lo,hi=min(available),max(available)
    return ("outside" if width<lo or width>hi else "off-grid"),None

def review(mode,version,clock,fields):
    if mode != "absolute-width":
        return "incompatible"
    if version is None or clock is None:
        return "unresolved"
    if version!="v1" or clock!="e1":
        return "incompatible"
    if "position" not in fields:
        return "unresolved"
    return "represented-data"

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    a,b=BASE["A"],BASE["B"]
    require(invert(4,a)==("represented",1) and invert(4,b)==("represented",3),"two sign anchor")
    require(invert(5,a)==("off-grid",None),"grid anchor")
    require(invert(1,b)==("outside",None),"outside range")
    require(review("force","v1","e1",{"position"})=="incompatible","force typed")
    require(review("absolute-width","v1",None,{"position"})=="unresolved","unproved clock")
    require(review("absolute-width","v1","e1",set())=="unresolved","missing")
    require(review("absolute-width","v1","e1",{"position"})=="represented-data","data")
    count=0
    for o,g,k,n,s in product(range(-3,4),range(-4,5),range(6),range(-24,25),range(1,5)):
        w=F(n,s)
        require(invert(w,(o,g,k))==witness(w,(o,g,k)), f"exhaust {w} {o} {g} {k}")
        count+=1
    pairs=[(F(r-l),F(r+l,2)) for l,r in ((-2,2),(-1,3),(-3,1))]
    require(pairs==[(4,0),(4,1),(4,-1)],"same width distinct centers")
    print("width 4 A/B",invert(4,a),invert(4,b),"width 5 A",invert(5,a),"width 1 B",invert(1,b))
    print("same width, different centers",pairs)
    print("inverse vs exact forward table",count)
if __name__=="__main__":
    main()
