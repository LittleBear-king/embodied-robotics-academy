from fractions import Fraction as F
from itertools import product

def integrated(pieces, lo, hi):
    return sum((v*max(0,min(b,hi)-max(a,lo)) for a,b,v in pieces),F(0))

def tick_witness(pieces,lo,hi):
    expanded={t:v for a,b,v in pieces for t in range(a,b)}
    return sum((expanded[t] for t in range(lo,hi)),F(0))

def interval_signed(delta, dt0, dt1):
    if not 0<dt0<=dt1:
        return None
    values=(F(delta,dt0),F(delta,dt1))
    return min(values),max(values)

def rewoven(pieces,k):
    return tuple((a*k,b*k,v/k) for a,b,v in pieces)

def require(ok, why):
    if not ok: raise SystemExit(why)

def main():
    base=((0,1,F(2)),(1,3,F(-1)),(3,4,F(1)))
    a=(2,1)
    b=(2,2)
    require(F(*a)==2 and F(*b)==1,"native pace")
    require(interval_signed(-6,2,3)==(-3,-2) and interval_signed(6,2,3)==(2,3),"signed bounds")
    require(interval_signed(6,0,3) is None,"clock bound")
    require(integrated(base,0,4)==1 and integrated(base,1,4)==-1,"manual area")
    stretched=rewoven(base,3)
    require(stretched==((0,3,F(2,3)),(3,9,F(-1,3)),(9,12,F(1,3))),"manual retime")
    require(integrated(stretched,0,12)==1,"stretch area")
    count=0
    for n,m,k,u,v,w in product(range(1,4),range(1,4),range(1,4),range(-2,3),range(-2,3),range(-2,3)):
        end=n+m+k
        pts=((0,n,F(u)),(n,n+m,F(v)),(n+m,end,F(w)))
        for lo in range(end+1):
            for hi in range(lo,end+1):
                value=integrated(pts,lo,hi)
                require(value==tick_witness(pts,lo,hi),"rectangle vs tick")
                require(value==integrated(rewoven(pts,2),2*lo,2*hi),"matching endpoint stretch")
                count+=1
    print("same displacement 2; durations 1,2; rates 2,1")
    print("signed bounds -6/[2,3]",interval_signed(-6,2,3),"6/[2,3]",interval_signed(6,2,3))
    print("total displacement",integrated(base,0,4),"and",integrated(stretched,0,12),"after stretching")
    print("independent interval checks",count)
if __name__=="__main__":
    main()
