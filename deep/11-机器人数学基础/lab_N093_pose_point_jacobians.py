from math import sqrt


I=((1,0,0),(0,1,0),(0,0,1))
R=((0,-1,0),(1,0,0),(0,0,1))
P=(3,-2,5)
POINT=(1,-3,2)


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(a,s):
    return tuple(s*x for x in a)


def trans(m):
    return tuple(zip(*m))


def apply(m,a):
    return tuple(sum(x*y for x,y in zip(row,a)) for row in m)


def mul(a,b):
    return trans(tuple(apply(a,c) for c in trans(b)))


def hat(a):
    x,y,z=a
    return ((0,-z,y),(z,0,-x),(-y,x,0))


def block(a,b):
    return tuple((*x,*y) for x,y in zip(a,b))


def adj():
    return block(R,mul(hat(P),R))+block(((0,0,0),)*3,R)


def exp_step(x,h):
    v,w=x[:3],x[3:]
    a=tuple((*row,col) for row,col in zip(hat(w),v))+((0,0,0,0),)
    term=tuple(tuple(float(i==j) for j in range(4)) for i in range(4))
    out=term
    for n in range(1,12):
        term=tuple(scale(row,h/n) for row in mul(term,a))
        out=tuple(plus(x,y) for x,y in zip(out,term))
    return out


def measure(side,xi,h):
    base=tuple((*r,p) for r,p in zip(R,P))+((0,0,0,1),)
    d=exp_step(xi,h)
    return apply(mul(d,base) if side=="left" else mul(base,d),(*POINT,1))[:3]


def finite(side,xi,h=1e-5):
    pp,pm=measure(side,xi,h),measure(side,xi,-h)
    return tuple((a-b)/(2*h) for a,b in zip(pp,pm))


def diff(a,b):
    return sqrt(sum((x-y)**2 for x,y in zip(a,b)))


def main():
    y=plus(apply(R,POINT),P)
    left=block(I,tuple(scale(r,-1) for r in hat(y)))
    right=block(R,tuple(scale(r,-1) for r in mul(R,hat(POINT))))
    assert y==(6,-1,7)
    assert left==((1,0,0,0,7,1),(0,1,0,-7,0,6),(0,0,1,-1,-6,0))
    assert right==((0,-1,0,2,0,-1),(1,0,0,0,2,3),(0,0,1,-3,-1,0))
    print("PASS independently written exact 3x6 Jacobians")
    for j in range(6):
        e=tuple(float(i==j) for i in range(6))
        assert diff(finite("left",e),apply(left,e))<1e-8
        assert diff(finite("right",e),apply(right,e))<1e-8
    print("PASS central differences reproduce all twelve Jacobian columns for independent group updates")
    b=(2,-1,3,1,0,2)
    w=apply(adj(),b)
    assert w==(-8,-4,6,0,1,2)
    assert mul(left,adj())==right and apply(right,b)==(1,8,0)
    assert diff(finite("right",b),finite("left",w))<1e-8
    print("PASS same physical perturbation: adjoint and both Jacobians agree")
    assert diff(finite("right",b),finite("left",b))>1
    wrong=block(I,tuple(scale(r,-1) for r in hat(apply(R,POINT))))
    assert apply(wrong,w)!=apply(right,b)
    print("PASS same tuple on both sides and omitted origin offset are deliberate failures")
    select=((0,0,1),(1,0,0))
    measured=(6,8)
    residual=lambda pos:tuple(a-b for a,b in zip(apply(select,pos),measured))
    j=mul(select,right)
    h=1e-5
    f=tuple((a-b)/(2*h) for a,b in zip(residual(measure("right",b,h)),
                                              residual(measure("right",b,-h))))
    assert diff(f,apply(j,b))<1e-8
    assert apply(j,b)==(0,1)
    print("PASS sensor selection and residual order obey the chain rule")
    # Axis-fixed test would not reveal most angular columns.
    ux=(0,0,0,1,0,0)
    uy=(0,0,0,0,1,0)
    assert apply(left,ux)==(0,-7,-1) and apply(left,uy)==(7,0,-6)
    assert diff(finite("left",ux,1e-2), apply(left,ux))>1e-5
    assert diff(finite("left",ux,1e-4), apply(left,ux))<1e-6
    print("PASS nonlinear finite-difference error shrinks on suitable test scales")


if __name__=="__main__":
    main()

