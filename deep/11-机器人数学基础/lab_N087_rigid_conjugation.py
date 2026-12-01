from fractions import Fraction as Q


I=((1,0,0),(0,1,0),(0,0,1))
RZ=((0,-1,0),(1,0,0),(0,0,1))
RX=((1,0,0),(0,0,-1),(0,1,0))
RY=((0,0,1),(0,1,0),(-1,0,0))
IDENTITY=(I,(0,0,0))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def tr(m):
    return tuple(zip(*m))


def vec(m,p):
    return tuple(sum(x*y for x,y in zip(row,p)) for row in m)


def mul(a,b):
    return tr(tuple(vec(a,col) for col in tr(b)))


def compose(a,b):
    ra,ta=a
    rb,tb=b
    return mul(ra,rb),add(vec(ra,tb),ta)


def inverse(a):
    r,t=a
    rt=tr(r)
    return rt,tuple(-x for x in vec(rt,t))


def apply(a,p):
    return add(vec(a[0],p),a[1])


def conjugate(s,a):
    return compose(compose(s,a),inverse(s))


def main():
    a=(RZ,(1,2,3))
    b=(RX,(2,-1,0))
    s=(RY,(3,5,-2))
    p=(Q(1,2),Q(-3,4),Q(7,5))
    assert apply(compose(a,b),p)==apply(a,apply(b,p))
    assert compose(a,b)[1]==(2,4,3)
    assert compose(b,a)[1]==(3,-4,2)
    print("PASS frame-compatible composition, translation rotation, and noncommuting order")
    for t in (a,b,s):
        assert compose(inverse(t),t)==compose(t,inverse(t))==IDENTITY
        assert apply(inverse(t),apply(t,p))==p
    assert inverse(a)[1]==(-2,1,-3)!=tuple(-v for v in a[1])
    print("PASS two-sided inverses and negative-rotated translation")
    left=conjugate(s,compose(a,b))
    right=compose(conjugate(s,a),conjugate(s,b))
    assert left==right
    new_p=apply(s,p)
    assert apply(left,new_p)==apply(s,apply(a,apply(b,p)))
    print("PASS simultaneous frame relabeling preserves composition and point action")
    p0=(2,-3,4)
    to_p=(I,p0)
    turn=conjugate(to_p,(RZ,(0,0,0)))
    assert apply(turn,p0)==p0
    assert apply(turn,(3,-3,4))==(2,-2,4)
    assert turn[1]==(-1,-5,0)
    print("PASS rotation about an offset pivot from a conjugacy")
    # Different source and destination relabelings are not one conjugation.
    src=(I,(0,0,2))
    dst=(I,(1,-1,0))
    converted=compose(compose(dst,a),inverse(src))
    assert apply(converted,apply(src,p))==apply(dst,apply(a,p))
    assert converted!=conjugate(src,a)
    print("PASS distinct source and destination relabelings use two different factors")
    # Point minus point transforms as a direction, without t.
    u=(1,-2,3)
    delta=tuple(x-y for x,y in zip(apply(a,add(p,u)),apply(a,p)))
    assert delta==vec(RZ,u)==(2,1,3)!=apply(a,u)
    print("PASS additive translation is present only for point actions")


if __name__=="__main__":
    main()

