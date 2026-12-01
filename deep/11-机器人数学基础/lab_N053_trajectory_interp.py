"""Offline synthetic trajectory interpolation; exact rational arithmetic."""
from fractions import Fraction as F

def hermite(p0,p1,v0,v1,t,L=1):
    s=t/F(L)
    return ((2*s**3-3*s*s+1)*p0+(-2*s**3+3*s*s)*p1
            +(s**3-2*s*s+s)*L*v0+(s**3-s*s)*L*v1)

def linear_piece(k,s):
    return s if k==0 else F(1)

def hermite_piece(k,s):
    return hermite(0,1,0,0,s) if k==0 else hermite(1,1,0,0,s)

def natural_piece(k,s):
    if k==0:
        return (5*s-s**3)/4
    return 1+s/2-3*s*s/4+s**3/4

def inside(t,method=hermite_piece):
    if not 0<=t<=2:
        raise ValueError("outside sampled trajectory")
    k=0 if t<=1 else 1
    return method(k,F(t)-k)

def endpoint_difference(method,side,h):
    if side=="left":return (method(0,F(1))-method(0,F(1)-h))/h
    return (method(1,h)-method(1,F(0)))/h

def second_one_side(method,side,h):
    if side=="left":return (method(0,F(1))-2*method(0,F(1)-h)+method(0,F(1)-2*h))/h**2
    return (method(1,F(0))-2*method(1,h)+method(1,2*h))/h**2

def run():
    for f in [linear_piece,hermite_piece,natural_piece]:
        assert [inside(t,f) for t in [0,1,2]]==[0,1,1]
        assert f(0,F(1))==f(1,F(0))==1
    print("PASS shared knots and explicit piece continuity")
    for h in [F(1,8),F(1,16),F(1,32)]:
        assert endpoint_difference(linear_piece,"left",h)==1
        assert endpoint_difference(linear_piece,"right",h)==0
        assert endpoint_difference(hermite_piece,"left",h)==3*h-2*h*h
        assert endpoint_difference(hermite_piece,"right",h)==0
        assert second_one_side(hermite_piece,"left",h)==-6+12*h
        assert second_one_side(hermite_piece,"right",h)==0
    print("PASS linear C0 vs Hermite C1, but acceleration jumps")
    h=F(1,16)
    assert second_one_side(natural_piece,"left",h)==-F(3,2)+F(3,2)*h
    assert second_one_side(natural_piece,"right",h)==-F(3,2)+F(3,2)*h
    assert endpoint_difference(natural_piece,"left",h)==F(1,2)+3*h/4-h*h/4
    assert endpoint_difference(natural_piece,"right",h)==F(1,2)-3*h/4+h*h/4
    assert natural_piece(1,F(1,2))==F(35,32)>1
    for k,s in [(0,F(0)),(1,F(1))]:
        d=h if k==0 else -h
        assert (natural_piece(k,s+2*d)-2*natural_piece(k,s+d)+natural_piece(k,s))/h**2==-F(3,2)*h
    print("PASS natural spline C2, natural boundary values, and overshoot")
    L=F(2)
    assert hermite(0,1,0,6,F(1,2))==-F(1,4)
    assert (hermite(0,0,1,0,h,L)-hermite(0,0,1,0,0,L))/h==(1-h/L)**2
    print("PASS endpoint slope units and interpolation overshoot control")
    for t in [F(-1,10),F(21,10)]:
        try:inside(t)
        except ValueError:continue
        raise AssertionError("outside sample range was not refused")
    # Same interpolant and first/second endpoint derivatives; different continuation.
    tail=lambda t: natural_piece(1,F(t)-1)
    alternative=lambda t:tail(t)+(t-2)**3 if t>2 else inside(t,natural_piece)
    assert tail(F(2))==alternative(F(2))
    assert alternative(F(3))-tail(F(3))==1
    print("PASS out-of-range refusal and nonidentifiability despite C2 splice")
    assert inside(F(0))==0 and inside(F(2))==1
    assert inside(F(1,2),linear_piece)==inside(F(1,2),hermite_piece)
    assert inside(F(1,4),linear_piece)!=inside(F(1,4),hermite_piece)
    print("PASS agreement at selected interior samples can mask different paths")
if __name__=="__main__":
    run()

