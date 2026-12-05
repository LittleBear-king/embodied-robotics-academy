from fractions import Fraction as F
from itertools import product

def encode(x,lo,hi,k):
    if not lo<=x<=hi:
        return None
    return min(k-1,int((x-lo)*k/(hi-lo)))

def decode(i,lo,hi,k):
    if type(i) is not int or not 0<=i<k:
        raise ValueError("not a scalar token")
    return lo+F(2*i+1,2*k)*(hi-lo)

def witness(x,lo,hi,k):
    centers=[decode(i,lo,hi,k) for i in range(k)]
    if not lo<=x<=hi:
        return None
    return min(range(k),key=lambda i:(abs(centers[i]-x),-i))

def text_kind(token,lo,hi,k):
    if token in ("MISSING","END"):
        return token,None
    return "VALUE",decode(token,lo,hi,k)

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    box=(-1,1,4)
    grid=tuple(decode(i,*box) for i in range(4))
    require(grid==(F(-3,4),F(-1,4),F(1,4),F(3,4)),"paper centers")
    require(tuple(encode(x,*box) for x in (-2,-1,F(-1,2),0,1,2))==(None,0,1,2,3,None),"boundaries")
    require(text_kind("MISSING",*box)==("MISSING",None) and text_kind("END",*box)==("END",None)
            and text_kind(2,*box)==("VALUE",F(1,4)), "not a numeric placeholder")
    four=(F(1,8),)*4
    base=sum(four,F(0))
    reconstructed=sum((decode(encode(x,*box),*box) for x in four),F(0))
    require((base,reconstructed)==(F(1,2),F(1)),"increment drift")
    n=0
    for lo,w,k,den,x in product(range(-3,3),range(1,7),range(1,9),range(1,7),range(-30,31)):
        hi=lo+w; z=F(x,den)
        tag=encode(z,lo,hi,k)
        require(tag==witness(z,lo,hi,k),"boundary vs nearest")
        if tag is not None:
            require(abs(z-decode(tag,lo,hi,k))<=F(w,2*k),"in-range error")
        n+=1
    print("paper centers",grid,"boundary convention higher bin; upper endpoint last")
    print("four increments exact/reconstructed",base,reconstructed)
    print("independent lattice checks",n)
if __name__=="__main__":
    main()
