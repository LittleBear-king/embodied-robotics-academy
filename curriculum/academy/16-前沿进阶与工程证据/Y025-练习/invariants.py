from itertools import product,permutations
from fractions import Fraction as Q

def points(perm,sign,t,p):
    return tuple(t[k]+sign[k]*p[perm[k]] for k in (0,1))

def witness(perm,sign,t,p):
    m = tuple(tuple(s if i==j else 0 for j in (0,1))
              for i,s in zip(perm,sign))
    return tuple(sum(c*z for c,z in zip(row,p))+a for row,a in zip(m,t))

def d2(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))

def area2(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def measure(r):
    x0,y0,x1,y1=r
    return max(x1-x0,0)*max(y1-y0,0)

def intersect(a,b):
    return max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])

def iou(a,b):
    n=measure(intersect(a,b))
    return Q(n,measure(a)+measure(b)-n)

def need(got,want):
    if got!=want:
        raise SystemExit(f"{got!r} != {want!r}")

def main():
    a,b,c=(1,1),(4,1),(1,3)
    f=lambda p:points((0,1),(-1,1),(6,0),p)
    need((f(a),f(b),f(c)),((5,1),(2,1),(5,3)))
    need(d2(a,b),d2(f(a),f(b)))
    need((area2(a,b,c),area2(f(a),f(b),f(c))),(6,-6))
    need(tuple(f(f(p)) for p in (a,b,c)),(a,b,c))
    need(tuple(q-p for p,q in zip(f(a),f((-1,2)))),(2,1))
    need((d2((0,0),(3,4)),d2((0,0),(6,4))),(25,52))
    one,two=(0,0,4,2),(2,0,6,2)
    need(iou(one,two),Q(1,3))
    scale=lambda r: tuple(k*v for k,v in zip((2,3,2,3),r))
    need(iou(scale(one),scale(two)),Q(1,3))
    crop=(1,0,4,2)
    need(iou(intersect(one,crop),intersect(two,crop)),Q(2,3))
    grid=tuple(product(range(-1,2),repeat=2))
    count=0
    for perm,sign,t,a,b,c in product(tuple(permutations((0,1))),
                                       tuple(product((-1,1),repeat=2)),grid,grid,grid,grid):
        u,v,w=(points(perm,sign,t,p) for p in (a,b,c))
        need((u,v,w),tuple(witness(perm,sign,t,p) for p in (a,b,c)))
        need(d2(u,v),d2(a,b))
        det=sign[0]*sign[1]*(1 if perm==(0,1) else -1)
        need(area2(u,v,w),det*area2(a,b,c))
        count+=1
    need(count,52488)
    print("9 anchors; 52488 triple witnesses; signed area follows determinant")
    print("reflection preserves metric, reverses chirality; IoU 1/3 stays under full scaling, crop gives 2/3")

if __name__=="__main__":
    main()
