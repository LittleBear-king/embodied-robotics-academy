"""Fictitious counts only: no hardware, human records, files, or network."""
from fractions import Fraction as F
from itertools import product

def must(ok, detail):
    if not ok:
        raise SystemExit(str(detail))

def size(k):
    return sum(k)

def current(rows):
    return F(sum(k[0] for k in rows),sum(k[0]+k[1] for k in rows))

def complete(rows):
    p = tuple(F(k[0],size(k)) for k in rows)
    w = tuple(F(size(k),sum(map(size,rows))) for k in rows)
    return p,w

def diff(a, b):
    p,x=complete(a)
    q,y=complete(b)
    mix=sum((j-i)*(r+s)/2 for i,j,r,s in zip(x,y,p,q))
    rate=sum((s-r)*(i+j)/2 for i,j,r,s in zip(x,y,p,q))
    return mix,rate

def limits(rows):
    n=sum(map(size,rows))
    s=sum(k[0] for k in rows)
    u=sum(k[2] for k in rows)
    return F(s,n),F(s+u,n)

def binary_worlds(rows):
    sheet=[v for s,f,u in rows for v in (1,)*s+(0,)*f+(None,)*u]
    m=sheet.count(None)
    for unknown in product((0,1),repeat=m):
        it=iter(unknown)
        yield F(sum(next(it) if v is None else v for v in sheet),len(sheet))

def cross(rows):
    out=[]
    for h,l in product(*map(lambda k: binary_worlds((k,)),rows)):
        out.append((h+l)/2)
    return out

def std_limits(rows):
    a,b=(limits((k,)) for k in rows)
    return (a[0]+b[0])/2,(a[1]+b[1])/2

def main():
    early=((8,2,0),(1,1,0))
    late=((2,0,0),(6,4,0))
    must((current(early),current(late))==(F(3,4),F(2,3)),"raw")
    must(diff(early,late)==(F(-7,30),F(3,20)),"decomposition")
    a=((4,1,0),(3,2,0))
    b=((2,1,2),(1,1,3))
    must(current(b)==F(3,5),"available")
    must(limits(b)==(F(3,10),F(4,5)),"bounds")
    must(tuple(sorted({y-x for x,y in product(binary_worlds(a),binary_worlds(b))}))[::5]==(F(-2,5),F(1,10)),"opposing worlds")
    n=0
    for k in product(range(3), repeat=6):
        z=(k[:3],k[3:])
        if not all(map(size,z)):
            continue
        world=tuple(binary_worlds(z))
        must(limits(z)==(min(world),max(world)),z)
        std=cross(z)
        must(std_limits(z)==(min(std),max(std)),z)
        n+=1
    # Complete tables: cross-weight then average two telescoping paths.
    m=0
    for s,t,u,v in product(range(1,4),repeat=4):
        for a1,a2,b1,b2 in product(range(s+1),range(t+1),range(u+1),range(v+1)):
            a=((a1,s-a1,0),(a2,t-a2,0)); b=((b1,u-b1,0),(b2,v-b2,0))
            A=F(a1+a2,s+t); B=F(b1+b2,u+v)
            C=(F(a1,s)*u+F(a2,t)*v)/(u+v)
            D=(F(b1,u)*s+F(b2,v)*t)/(s+t)
            must(diff(a,b)==((C-A+B-D)/2,(D-A+B-C)/2),"paths")
            m+=1
    print("mix=-7/30 within=3/20 raw=-1/12")
    print("available=3/5 complete=[3/10,4/5] change=[-2/5,1/10]")
    print(f"independent_missing_tables={n} independent_complete_tables={m}")

if __name__=="__main__":
    main()
