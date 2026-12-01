"""Exact offline composite quadrature with synthetic motion data."""
from fractions import Fraction as F

def velocity(t):return 1+t*t+t**4
def primitive(t):return t+t**3/3+t**5/5

def mid(fn,n):
    assert n>0
    h=F(1,n)
    return h*sum(fn((i+F(1,2))*h) for i in range(n))

def trap(fn,n):
    assert n>0
    h=F(1,n)
    return h*((fn(F(0))+fn(F(1)))/2+sum(fn(i*h) for i in range(1,n)))

def run():
    ref=primitive(F(1))-primitive(F(0))
    assert ref==F(23,15)
    assert mid(velocity,1)==F(21,16)
    assert trap(velocity,1)==2
    print("PASS independent primitive and manual one-panel estimates")
    errors_m=[]
    errors_t=[]
    for n in [2,4,8,16,32]:
        h=F(1,n)
        m,t=mid(velocity,n),trap(velocity,n)
        em,et=m-ref,t-ref
        assert em==-h*h/4+7*h**4/240
        assert et==h*h/2-h**4/30
        assert em<0<et
        assert abs(em)<=14*h*h/24 and abs(et)<=14*h*h/12
        errors_m.append(abs(em));errors_t.append(abs(et))
        print(f"n={n:2d} h={float(h):.6f} midpoint_signed={float(em):+.9f} trapezoid_signed={float(et):+.9f}")
    for errors in [errors_m,errors_t]:
        assert all(3.8<a/b<4.01 for a,b in zip(errors,errors[1:]))
    print("PASS both methods converge with second order and opposite signs")
    for n in [1,2,4,8]:
        h=F(1,n)
        t,m=trap(velocity,n),mid(velocity,n)
        assert trap(velocity,2*n)==(t+m)/2
        coarse=(t+2*m)/3
        assert coarse-ref==h**4/120
        assert (t+2*m-3*ref)/(trap(velocity,2*n)+2*mid(velocity,2*n)-3*ref)==16
    print("PASS shared-grid identity and leading-term cancellation")
    q=lambda t:t*t
    assert trap(q,8)-F(1,3)==F(1,384)
    assert mid(q,8)-F(1,3)==-F(1,768)
    assert trap(lambda t:1+3*t,4)==mid(lambda t:1+3*t,4)==F(5,2)
    print("PASS exact linear fixture does not identify actual order")
    a,b=F(1,32),F(3,32)
    bump=lambda t:(t-a)**2*(b-t)**2 if a<t<b else F(0)
    exact_bump=(b-a)**5/30
    assert exact_bump>0
    assert trap(bump,2)==mid(bump,2)==trap(bump,4)==mid(bump,4)==0
    assert mid(bump,8)>0
    print("PASS sample agreement may miss an unsampled nonzero region")
    assert trap(velocity,8)>ref
    assert abs((trap(velocity,16)-trap(velocity,8))/3 + trap(velocity,16)-ref) < F(1,100000)
    assert trap(lambda t:2*t-1,8)==0
    assert mid(lambda t:abs(2*t-1),8)==F(1,2)
    print("PASS estimated correction versus truth and signed net versus total")
if __name__=="__main__":
    run()

