"""Synthetic palm/finger coordinates; point vectors and direction vectors."""
from itertools import permutations,product
import numpy as np

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def basis_ok(c):
    return all(dot(c[i],c[j])==int(i==j) for i in range(3) for j in range(3)) and cross(c[0],c[1])==c[2]

def forward(c,o,x,point):
    if not basis_ok(c):
        raise ValueError("orthonormal right-handed basis required")
    return tuple(sum(c[j][i]*x[j] for j in range(3))+point*o[i] for i in range(3))

def inverse(c,o,y,point):
    if not basis_ok(c):
        raise ValueError("orthonormal right-handed basis required")
    d=tuple(y[i]-point*o[i] for i in range(3))
    return tuple(dot(a,d) for a in c)

def homogeneous(c,o):
    h=np.eye(4,dtype=np.int64)
    h[:3,:3]=np.asarray(c,dtype=np.int64).T
    h[:3,3]=o
    return h

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def all_bases():
    for perm in permutations(range(3)):
        for signs in product((-1,1),repeat=3):
            c=tuple(tuple(signs[j] if i==perm[j] else 0 for i in range(3)) for j in range(3))
            if basis_ok(c):
                yield c

def main():
    c=((0,1,0),(-1,0,0),(0,0,1))
    o=(4,2,0)
    x=(2,1,0)
    check(forward(c,o,x,True)==(3,4,0),"known point")
    check(forward(c,o,x,False)==(-1,2,0),"known direction")
    check(inverse(c,o,(3,4,0),True)==x,"point inverse")
    check(inverse(c,o,(-1,2,0),False)==x,"direction inverse")
    mirror=((1,0,0),(0,1,0),(0,0,-1))
    check(not basis_ok(mirror),"mirror rejected")
    try:
        forward(mirror,o,x,True)
    except ValueError:
        pass
    else:
        raise RuntimeError("mirroring passed invalid basis gate")
    d=((1,0,0),(0,0,1),(0,-1,0))
    j=(1,0,2)
    nested=forward(c,o,forward(d,j,x,True),True)
    wrong_order=forward(d,j,forward(c,o,x,True),True)
    check(nested!=wrong_order and tuple((homogeneous(c,o)@homogeneous(d,j)@(*x,1))[:3])==nested,
          "nested frame chain")
    tip=(0,2,0)
    local_vector=tuple(tip[i]-x[i] for i in range(3))
    difference=tuple(a-b for a,b in zip(forward(c,o,tip,True),forward(c,o,x,True)))
    check(difference==forward(c,o,local_vector,False),"point difference")
    total=0
    for c in all_bases():
        for o in ((4,2,0),(-1,3,5)):
            for x in ((0,0,0),(2,1,0),(-4,0,3)):
                for k in (0,1):
                    y=forward(c,o,x,k)
                    h=homogeneous(c,o)
                    check(tuple((h@(*x,k))[:3])==y and inverse(c,o,y,k)==x,"finite fixture")
                    total+=1
    check(total==288,"signed-permutation basis inventory")
    print(f"{total} finite integer cases; point, direction, inverse, mirror and nesting controls")
if __name__=="__main__":
    main()
