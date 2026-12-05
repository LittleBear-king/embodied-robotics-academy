from fractions import Fraction as Q
from itertools import product

def quant(x,step):
    a=abs(x)/step+Q(1,2)
    return (1 if x>=0 else -1)*(a.numerator//a.denominator)*step

def transform(pair,step):
    a,b=pair
    m,d=Q(a+b,2),Q(b-a,2)
    h=quant(d,step)
    return m-h,m+h

def oracle(pair,step):
    a,b=pair
    center=Q(a+b,2)
    options=((center-z,center+z) for k in range(-32,33) for z in (k*step,))
    return min(options,key=lambda v:(sum((x-y)**2 for x,y in zip(pair,v)),-abs(v[1]-v[0])))

def squared(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))

def contrast(p):
    return p[1]-p[0]

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    src=(9,11)
    flat=transform(src,4)
    need(flat,(10,10))
    need(squared(src,flat),2)
    need(squared(src,(8,12)),2)
    need((contrast(src),contrast(flat),contrast((8,12))),(2,0,4))
    need(transform((8,12),4),(6,14))
    need(transform((12,8),4),(14,6))
    need(transform((5,5),7),(5,5))
    left,right=(8,10),(10,12)
    need((right[0]-left[1],transform(right,4)[0]-transform(left,4)[1]),(0,2))
    need(tuple(contrast(transform(p,4)) for p in ((9,11),(8,12),(9,11))),(0,8,0))
    n=0
    for a,b,s in product(range(33),range(33),range(1,10)):
        got=transform((a,b),s)
        need(got,oracle((a,b),s))
        need(sum(got),a+b)
        need(squared((a,b),got),Q((contrast((a,b))-contrast(got))**2,2))
        n+=1
    need(n,9801)
    print("9 anchors; 9801 finite checks: coefficient rounding == sample-space search")
    print("SSE 2 can erase or strengthen edge; block boundary 0->2; temporal contrast 2,4,2 -> 0,8,0")
if __name__=="__main__":
    main()
