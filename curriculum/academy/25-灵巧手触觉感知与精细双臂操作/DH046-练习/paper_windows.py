from itertools import product, combinations_with_replacement
import numpy as np


def windows(intervals,a,b,p,q):
    merged=[]
    for l,u in sorted(intervals):
        if merged and l<=merged[-1][1]:
            v,w=merged[-1]
            merged[-1]=(v,max(w,u))
        else:
            merged.append((l,u))
    robust=tuple((l+a+p,u-b-q) for l,u in merged if l+a+p<=u-b-q)
    possible=tuple((l+a-q,u-b+p) for l,u in merged if l+a<=u-b)
    return robust,possible


def contains(c,windows):
    return any(l<=c<=u for l,u in windows)


def direct(intervals,centers,a,b,p,q):
    centers=np.array(centers,dtype=int)
    dx=np.arange(-p,q+1)
    band=np.arange(-2*a,2*b+1)
    points=2*(centers[:,None,None]+dx[None,:,None])+band[None,None,:]
    cover=np.zeros(points.shape,bool)
    for l,u in intervals:
        cover|=(2*l<=points)&(points<=2*u)
    fits=cover.all(axis=2)
    return tuple(fits.all(axis=1)),tuple(fits.any(axis=1))


def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def check(intervals,centers,a,b,p,q):
    r,s=windows(intervals,a,b,p,q)
    exact=tuple(contains(c,r) for c in centers),tuple(contains(c,s) for c in centers)
    need(exact==direct(intervals,centers,a,b,p,q),(intervals,a,b,p,q))
    need(all(not x or y for x,y in zip(*exact)),"forall implies exists")
    return r,s


def main():
    endpoints=(-2,0,2,4)
    segments=tuple((l,u) for l,u in product(endpoints,repeat=2) if l<=u)
    options=((),)+tuple((s,) for s in segments)+tuple(combinations_with_replacement(segments,2))
    centers=tuple(range(-5,8))
    count=0
    for intervals in options:
        for a,b,p,q in product(range(3),repeat=4):
            check(intervals,centers,a,b,p,q)
            count+=1
    rs=check(((0,4),(6,10)),tuple(range(-1,12)),1,1,1,0)
    need(rs==(((2,3),(8,9)),((1,4),(7,10))),"asymmetric example")
    need(check(((0,4),(4,8)),centers,2,2,1,1)[0]==((3,5),),"touch merge")
    need(check(((0,4),(6,10)),(5,),3,3,0,0)==((),()),"hidden gap")
    need(check(((0,4),),centers,1,1,1,1)[0]==((2,2),),"closed singleton")
    need(check(((0,1),),centers,1,1,2,2)==((),()),"no base fits")
    need(check((),centers,0,0,0,0)==((),()),"empty support")
    print(f"paper only: {count} finite dictionaries and 6 fixed controls")
    print("exact interval endpoints and NumPy half-cell coverage agree")


if __name__ == "__main__":
    main()
