"""Paper polynomial differential audit; no mechanical model or devices."""
from fractions import Fraction as F


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def scale(s,a):
    return tuple(s*x for x in a)


def mapping(q):
    u,v=q
    return u+2*v, u*v+v*v


def analytic(q,d):
    u,v=q
    a,b=d
    return a+2*b, v*a+(u+2*v)*b


def secant(q,d,e):
    return scale(1/e,sub(mapping(add(q,scale(e,d))),mapping(q)))


def central(q,d,e):
    return scale(1/(2*e),sub(mapping(add(q,scale(e,d))),mapping(sub(q,scale(e,d)))))


def main():
    for name,q,d,expected in (
        ("regular",(2,1),(3,-1),(1,-1)),
        ("singular_direction",(0,1),(-2,1),(0,0)),
    ):
        result=analytic(q,d)
        a,b=d
        require(result==expected,name)
        for e in (F(1,2),F(1,4),F(1,8)):
            require(central(q,d,e)==result,"exact central for this quadratic")
            require(sub(secant(q,d,e),result)==(0,e*(a*b+b*b)),"one-sided remainder")
        require(mapping(add(q,d)) != add(mapping(q),result),"not an affine map")
        print(name,"local="+str(result),"secant_half="+str(secant(q,d,F(1,2))))
    for q, expected_rank in (((2,1),2),((0,1),1),((-2,1),2)):
        col0 = central(q,(1,0),F(1,2))
        col1 = central(q,(0,1),F(1,2))
        det = col0[0]*col1[1] - col0[1]*col1[0]
        need_rank = 2 if det else (1 if any(col0+col1) else 0)
        require(det==q[0] and need_rank==expected_rank,"rank witness from sampled columns")
    print("checks=analytic_vs_central,one_sided_remainder,local_not_finite,rank_cases")


if __name__ == "__main__":
    main()
