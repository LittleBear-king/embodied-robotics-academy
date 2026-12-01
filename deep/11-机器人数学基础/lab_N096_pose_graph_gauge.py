from fractions import Fraction as Q


I=((1,0),(0,1))
R=((0,-1),(1,0))


def tr(a):
    return tuple(zip(*a))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mv(a,b):
    return tuple(dot(r,b) for r in a)


def mul(a,b):
    return tuple(tuple(dot(r,c) for c in tr(b)) for r in a)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def neg(a):
    return tuple(-x for x in a)


def compose(a,b):
    return mul(a[0],b[0]),add(mv(a[0],b[1]),a[1])


def inverse(a):
    r=tr(a[0])
    return r,neg(mv(r,a[1]))


def rel(a,b):
    return compose(inverse(a),b)


def rank(a):
    rows=[list(map(Q,r)) for r in a]
    k=0
    for j in range(len(rows[0])):
        p=next((i for i in range(k,len(rows)) if rows[i][j]),None)
        if p is None:
            continue
        rows[k],rows[p]=rows[p],rows[k]
        head=rows[k][j]
        rows[k]=[v/head for v in rows[k]]
        for i in range(k+1,len(rows)):
            c=rows[i][j]
            rows[i]=[u-c*v for u,v in zip(rows[i],rows[k])]
        k+=1
    return k


def main():
    j=((-1,1,0),(0,-1,1),(-1,0,1))
    h=mul(tr(j),j)
    assert rank(j)==rank(h)==2
    assert mv(j,(1,1,1))==(0,0,0)
    print("PASS exact gauge nullspace of relative position graph")
    anchored=j+((1,0,0),)
    assert rank(anchored)==3
    disconnected=((-1,1,0,0),(0,0,-1,1))
    assert rank(disconnected)==2 and rank(disconnected+((1,0,0,0),))==3
    assert rank(disconnected+((1,0,0,0),(0,0,1,0)))==4
    print("PASS one independent hard anchor per connected scalar component")
    z=(2,2,5)
    x=(Q(0),Q(7,3),Q(14,3))
    r=add(mv(j,x),neg(z))
    assert r==(Q(1,3),Q(1,3),Q(-1,3))
    assert mv(tr(j),r)==(0,0,0)
    assert dot(r,r)/2==Q(1,6)
    print("PASS paper anchored least squares retains nonzero inconsistent cycle residual")
    for c in (5,-3,Q(1,2)):
        assert add(mv(j,add(x,(c,)*3)),neg(z))==r
    for d in ((0,1,0),(0,0,1),(0,-2,3)):
        rr=add(mv(j,add(x,d)),neg(z))
        assert dot(rr,rr)==dot(r,r)+dot(mv(j,d),mv(j,d))
    print("PASS changing gauge changes absolute coordinates but not edge fit or optimality")
    g0=(I,(1,0))
    g1=(R,(2,1))
    g2=(I,(-1,3))
    shift=(R,(5,-2))
    chain=(g0,g1,g2)
    shifted=tuple(compose(shift,p) for p in chain)
    for i,k in ((0,1),(1,2),(0,2)):
        assert rel(chain[i],chain[k])==rel(shifted[i],shifted[k])
    assert shifted[0]!=g0
    assert rel(shifted[0],shifted[2])==compose(rel(g0,g1),rel(g1,g2))
    print("PASS planar pose graph gauge preserved under arbitrary common rigid left action")
    world_anchor=(1,0,0)
    assert dot(world_anchor,(1,1,1))==1
    assert mv(h,(1,1,1))==(0,0,0)
    damped=tuple(tuple(v+int(i==k) for k,v in enumerate(row)) for i,row in enumerate(h))
    assert rank(damped)==3 and mv(j,(2,2,2))==(0,0,0)
    print("PASS damping can make inversion possible without adding observation")


if __name__=="__main__":
    main()

