"""Synthetic fixed-point Jacobian tests; standard library, no device I/O."""
from math import hypot, isclose

P = (3.0, 4.0)

def values(p):
    x,y = p
    return hypot(x,y)-4, hypot(x-3,y)-5, x*y

def jacobian(p):
    x,y=p
    a,b=hypot(x,y),hypot(x-3,y)
    return ((x/a,y/a),((x-3)/b,y/b),(y,x))

def mul(j,d):
    return [sum(a*b for a,b in zip(row,d,strict=True)) for row in j]

def offset(p,d,t):
    return tuple(x+t*v for x,v in zip(p,d,strict=True))

def difference(fn,d,h):
    return [(a-b)/(2*h) for a,b in zip(fn(offset(P,d,h)),
                                      fn(offset(P,d,-h)),strict=True)]

def close(actual,expected,tol=1e-7):
    assert len(actual)==len(expected)
    assert all(isclose(a,b,abs_tol=tol,rel_tol=0)
               for a,b in zip(actual,expected,strict=True)), (actual,expected)

def run():
    close(values(P),(1,-1,12))
    east=(1,0)
    radial=(.6,.8)
    tangent=(.8,-.6)
    arbitrary=(-2,1)
    directions=[east,radial,tangent,arbitrary]
    expected=[(.6,0,4),(1,.8,4.8),(0,-.6,1.4),(-.4,1,-5)]
    j=jacobian(P)
    for d,want in zip(directions,expected,strict=True):
        close(mul(j,d),want)
        close(difference(values,d,1e-4),want)
    print("PASS four hand directions and independent vector differences")
    close(mul(j,(1.8,2.4)),[3*v for v in expected[1]])
    close(mul(j,(-.6,-.8)),[-v for v in expected[1]])
    left=mul(j,(4*east[0]-2*tangent[0],4*east[1]-2*tangent[1]))
    right=[4*a-2*b for a,b in zip(expected[0],expected[2],strict=True)]
    close(left,right)
    print("PASS speed factor, reversal and linear superposition")
    for d in [radial,tangent,arbitrary]:
        h=.125
        residuals=[]
        for _ in range(4):
            candidate=[a+h*b for a,b in zip(values(P),mul(j,d),strict=True)]
            exact=values(offset(P,d,h))
            # Convert area channel by reference 1 metre before infinity norm.
            residuals.append(max(abs(a-b) for a,b in zip(exact,candidate,strict=True)))
            h/=2
        assert all(3.8<a/b<4.2 for a,b in zip(residuals,residuals[1:]))
    print("PASS one-sided vector linearization quadratic remainder")
    fn=lambda p: (values(p)[1],values(p)[0],values(p)[2])
    close(difference(fn,east,1e-4),(0,.6,4))
    assert abs(difference(fn,east,1e-4)[0]-mul(j,east)[0])>.5
    print("PASS channel permutation fails even with unchanged dimensions")
    weak=((.6,.8),(0.0,1.0))
    wrong=tuple(zip(*weak,strict=True))
    assert len(mul(wrong,east))==len(mul(weak,east))
    assert abs(mul(wrong,east)[1]-difference(lambda p:values(p)[:2],east,1e-4)[1])>.7
    print("PASS square transpose has correct shape but incorrect prediction")
    kink=lambda p: (abs(p[0]-3),)
    assert difference(kink,east,.125)==[0.0]
    for d in [east,(-1,0)]:
        assert kink(offset(P,d,.125))[0]/.125==1
    print("PASS kink may have one-sided derivatives that violate linearity")
if __name__=="__main__":
    run()

