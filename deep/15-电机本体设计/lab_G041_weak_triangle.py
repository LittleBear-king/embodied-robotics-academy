"""Exact 2D toy weak-form assembly; no physical machine or solver claims."""
from fractions import Fraction as F

XY=((0,0),(1,0),(1,1),(0,1))
TRI=((0,1,2),(0,2,3))
GIVEN={0:F(1),3:F(-2)}
# Boundary conormal q = nu*dA/dn; each edge length = 1 in this unit square.
Q={(0,1):F(3),(1,2):F(2),(2,3):F(-3)}


def dot(u,v):
    return sum(x*y for x,y in zip(u,v))


def assemble(elements,body=F(0),boundary=None):
    matrix=[[F(0) for _ in XY] for _ in XY]
    rhs=[F(0) for _ in XY]
    for row in elements:
        ((x0,y0),(x1,y1),(x2,y2))=[XY[i] for i in row]
        d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if not d:
            raise ValueError("degenerate triangle")
        area=F(abs(d),2)
        g=((F(y1-y2,d),F(x2-x1,d)),
           (F(y2-y0,d),F(x0-x2,d)),
           (F(y0-y1,d),F(x1-x0,d)))
        for a,i in enumerate(row):
            rhs[i]+=body*area/3
            for b,j in enumerate(row):
                matrix[i][j]+=area*dot(g[a],g[b])
    for (i,j),q in (boundary or {}).items():
        if (i,j) not in ((0,1),(1,2),(2,3),(3,0)):
            raise ValueError("fixture handles unit external edges only")
        rhs[i]+=q/2
        rhs[j]+=q/2
    return matrix,rhs


def solve_free(matrix,rhs,given=GIVEN):
    i,j=[k for k in range(4) if k not in given]
    (a,b),(c,d)=(tuple(matrix[x][y] for y in (i,j)) for x in (i,j))
    s,t=(rhs[k]-sum(matrix[k][g]*v for g,v in given.items()) for k in (i,j))
    det=a*d-b*c
    if det<=0:
        raise ValueError("restricted block must be SPD in this exercise")
    data={**given,i:(d*s-b*t)/det,j:(a*t-c*s)/det}
    return [data[i] for i in range(4)]


def res(m,a,l):
    return [dot(row,a)-b for row,b in zip(m,l)]


def verify():
    m,l=assemble(TRI,boundary=Q)
    # Hand gradient (2,-3), hand samples at four points.
    exact=[F(1),F(3),F(0),F(-2)]
    hand=[list(map(F,r)) for r in ((1,"-1/2",0,"-1/2"),
          ("-1/2",1,"-1/2",0),(0,"-1/2",1,"-1/2"),
          ("-1/2",0,"-1/2",1))]
    assert m==hand and l==list(map(F,("3/2","5/2","-1/2","-3/2")))
    assert solve_free(m,l)==exact
    assert res(m,exact,l)==[F(-1),F(0),F(0),F(-1)]
    assert all(sum(row)==0 for row in m)
    assert all(m[i][j]==m[j][i] for i in range(4) for j in range(4))
    backwards=tuple(tuple(reversed(q)) for q in TRI)
    assert assemble(backwards,boundary=Q)==(m,l)
    shift=[v+F(7) for v in exact]
    assert [dot(row,shift) for row in m]==[dot(row,exact) for row in m]
    ma,all_rhs=assemble(TRI,boundary={**Q,(3,0):F(-2)})
    assert res(ma,exact,all_rhs)==[F(0)]*4
    assert sum(all_rhs)==0
    _,bad_rhs=assemble(TRI,body=F(2))
    assert bad_rhs==list(map(F,("2/3","1/3","2/3","1/3")))
    assert sum(bad_rhs)==2  # incompatible all-natural: test constant 1
    _,good_rhs=assemble(TRI,body=F(2),boundary={(1,2):F(-2)})
    assert sum(good_rhs)==0  # compatibility, not a chosen reference
    wrong=Q|{(1,2):F(-2)}
    _,wrong_rhs=assemble(TRI,boundary=wrong)
    assert res(m,exact,wrong_rhs)==[F(-1),F(2),F(2),F(-1)]
    try:
        assemble(((0,1,1),))
    except ValueError:
        pass
    else:
        raise AssertionError("degenerate element not rejected")
    return m,l,exact,wrong_rhs


if __name__=="__main__":
    m,l,a,bad=verify()
    print("PASS: affine patch, exact mixed residual, orientation, nullspace, natural compatibility")
    print("node solution",list(map(str,a)),"B=(dA/dy,-dA/dx)",(-3,-2))
    print("mixed residual KA-f",list(map(str,res(m,a,l))))
    print("flipped right boundary residual",list(map(str,res(m,a,bad))))
    print("TEACHING ONLY: invented unit square, no real motor field or validation.")
