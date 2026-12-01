from fractions import Fraction as Q
from itertools import combinations


P=((0,0,0),(2,0,0),(0,3,0),(0,0,5))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def d2(a,b):
    d=sub(a,b)
    return dot(d,d)


def volume6(points):
    p,a,b,c=points
    u,v,w=(sub(i,p) for i in (a,b,c))
    cross=(v[1]*w[2]-v[2]*w[1],v[2]*w[0]-v[0]*w[2],v[0]*w[1]-v[1]*w[0])
    return dot(u,cross)


def signature(points):
    return tuple(d2(a,b) for a,b in combinations(points,2))


def main():
    r=lambda p:(p[2]+3,p[0]-2,p[1]+5)
    mirror=lambda p:(-p[0]+3,p[1]-2,p[2]+5)
    rp=tuple(map(r,P))
    mp=tuple(map(mirror,P))
    assert signature(P)==(4,9,25,13,29,34)
    assert signature(rp)==signature(P)
    assert volume6(P)==volume6(rp)==30
    print("PASS explicit proper orthogonal motion: six squared distances and oriented volume")
    assert signature(mp)==signature(P)
    assert volume6(mp)==-30
    assert volume6((P[0],P[2],P[1],P[3]))==-30
    print("PASS reflection preserves all distances; fixed label order reveals handedness")
    vectors=[sub(p,P[0]) for p in P[1:]]
    for i,(a,p) in enumerate(zip(vectors,P[1:])):
        for j,(b,q) in enumerate(zip(vectors,P[1:])):
            alpha=Q(d2(p,P[0])+d2(q,P[0])-d2(p,q),2)
            assert alpha==dot(a,b)==((4,0,0),(0,9,0),(0,0,25))[i][j]
    print("PASS Gram entries recovered independently from labelled distances")
    planar=P[:3]+((1,1,0),)
    reflect_z=lambda p:(p[0],p[1],-p[2])
    assert tuple(map(reflect_z,planar))==planar
    assert volume6(planar)==0
    thin=P[:3]+((0,0,Q(1,1000)),)
    assert volume6(thin)==Q(3,500)
    print("PASS coplanar markers cannot reveal normal reflection; thin set is fragile")
    wrong_units=tuple(tuple(1000*x for x in p) for p in P)
    shear=tuple((x+y,y,z) for x,y,z in P)
    assert signature(wrong_units)==tuple(1_000_000*x for x in signature(P))
    assert volume6(wrong_units)==30*1_000_000_000
    assert signature(shear)!=signature(P) and volume6(shear)==volume6(P)
    print("PASS unit scaling and determinant-one shear are not rigid transforms")
    u,v,w=(sub(P[i],P[0]) for i in (1,2,3))
    x=tuple(i+2*j-k for i,j,k in zip(u,v,w))
    coefficients=[Q(dot(x,a),dot(a,a)) for a in (u,v,w)]
    assert coefficients==[1,2,-1]
    rotated_edges=[sub(rp[i],rp[0]) for i in (1,2,3)]
    target=tuple(rp[0][j]+sum(c*a[j] for c,a in zip(coefficients,rotated_edges)) for j in range(3))
    assert target==r(x)
    print("PASS labeled noncoplanar basis predicts an independent test point")


if __name__=="__main__":
    main()

