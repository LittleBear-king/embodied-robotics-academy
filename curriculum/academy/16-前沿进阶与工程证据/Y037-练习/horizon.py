from fractions import Fraction as Q
from itertools import product

def bound(a,e0,w,h):
    b=[e0]
    for _ in range(h):
        b.append(abs(a)*b[-1]+w)
    return tuple(b)

def corners(a,e0,w,h):
    maxima=[]
    for k in range(h+1):
        states=[]
        for u in product((-1,1),repeat=k+1):
            x=e0*u[0]
            for s in u[1:]:
                x=a*x+w*s
            states.append(abs(x))
        maxima.append(max(states))
    return tuple(maxima)

def take(bounds,limits,expires,ready,cut):
    if ready>cut or bounds[0]>limits[0] or expires<0:
        return 0
    for k,b in enumerate(bounds[1:],1):
        if k>expires or b>limits[k]:
            return k-1
    return len(bounds)-1

def oracle_take(bounds,limits,expires,ready,cut):
    return max((k for k in range(len(bounds))
                if ready<=cut and k<=expires
                and all(x<=y for x,y in zip(bounds[:k+1],limits))),default=0)

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    u=bound(2,0,1,3)
    need(u,(0,1,3,7))
    need(corners(-2,0,1,3),u)
    need(bound(Q(1,2),8,1,3),(8,5,Q(7,2),Q(11,4)))
    need(take(u,(3,)*4,3,0,0),2)
    need(take(u,(3,)*4,1,0,0),1)
    need(take(u,(9,)*4,3,1,0),0)
    need(take(u,(9,0,9,9),3,0,0),0)
    need(take((8,5,3),(7,7,7),2,0,0),0)
    need(take(u,(9,)*4,-1,0,0),0)
    n=m=0
    for a,e0,w,h in product((Q(-2),Q(-1,2),Q(0),Q(1,2),Q(1),Q(2)),
                            (Q(0),Q(1),Q(3)),(Q(0),Q(1,2),Q(2)),range(6)):
        lo=bound(a,e0,w,h)
        hi=corners(a,e0,w,h)
        need(lo,hi)
        n+=1
        for limit,exp,ready,cut in product((Q(0),Q(1),Q(3),Q(8)),range(-1,6),(0,1),(0,1)):
            limits=tuple(limit if j%2==0 else limit+Q(1,2) for j in range(h+1))
            need(take(lo,limits,exp,ready,cut),oracle_take(hi,limits,exp,ready,cut))
            m+=1
    need((n,m),(324,36288))
    print("9 anchors; 324 envelope cases and 36288 prefix cases, independent signed corners")
    print("gain 2 / radius 1: 0,1,3,7; cap 3 permits prefix 2 unless evidence expires earlier")
    print("paper decisions only; no execution or device limits")

if __name__=="__main__":
    main()
