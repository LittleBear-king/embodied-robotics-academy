from fractions import Fraction as F
from itertools import product

def bounds(change,elapsed):
    if change is None or elapsed is None:
        return "UNKNOWN",None
    c,d=change
    a,b=elapsed
    if c<0 or c>d or a>b:
        return "INVALID",None
    if a<=0:
        return "NO_CERTIFIED_POSITIVE_WINDOW",None
    return "BOUNDED",(F(8000*c,b),F(8000*d,a))

def windows(deltas,width):
    return tuple(F(8000*sum(deltas[k:k+width]),width)
                 for k in range(len(deltas)-width+1))

def eq(a,b):
    if a!=b:
        raise AssertionError((a,b))

def main():
    eq(bounds((290,310),(9,11)),("BOUNDED",(F(2320000,11),F(2480000,9))))
    eq(bounds((300,300),(10,10)),("BOUNDED",(240000,240000)))
    eq(bounds((0,0),(9,11)),("BOUNDED",(0,0)))
    eq(bounds(None,(9,11)),("UNKNOWN",None))
    eq(bounds((1,2),None),("UNKNOWN",None))
    eq(bounds((1,2),(0,11)),("NO_CERTIFIED_POSITIVE_WINDOW",None))
    eq(bounds((1,2),(-1,0)),("NO_CERTIFIED_POSITIVE_WINDOW",None))
    eq(bounds((2,1),(9,11)),("INVALID",None))
    eq(bounds((1,2),(11,9)),("INVALID",None))
    smooth=(20,20,20,20,20,20)
    burst=(0,0,60,60,0,0)
    eq((windows(smooth,6),windows(burst,6)),((160000,),(160000,)))
    eq((max(windows(smooth,2)),max(windows(burst,2))),(160000,480000))
    eq(windows(burst,2),(0,240000,480000,240000,0))
    n=0
    intervals=[(i,j) for i in range(7) for j in range(i,7)]
    for change,elapsed in product(intervals,intervals):
        possibles={F(8*octets,1)/F(t,1000) for octets,t in product(range(change[0],change[1]+1),
                      range(elapsed[0],elapsed[1]+1)) if t>0}
        want=("NO_CERTIFIED_POSITIVE_WINDOW",None) if elapsed[0]==0 else (
            "BOUNDED",(min(possibles),max(possibles)))
        eq(bounds(change,elapsed),want)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent ratio-set contrasts")
    print("Equal six-slot average 160000 bit/s, two-slot rolling peaks 160000 vs 480000 bit/s")
    print("290..310 octets over 9..11 ms -> [2320000/11, 2480000/9] bit/s")

if __name__=="__main__":
    main()
