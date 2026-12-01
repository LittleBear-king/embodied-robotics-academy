"""Exact planar work along synthetic polylines, no external data or hardware."""
from fractions import Fraction as F

A=(0,0)
B=(2,1)
LOW=[A,(2,0),B]
HIGH=[A,(0,1),B]

def conservative(x,y):
    return 2*x+y,x+6*y
def phi(x,y):
    return x*x+x*y+3*y*y
def rotational(x,y):
    return -y,x

def segment(field,a,b,n=4,reparameterize=False):
    assert n>0 and n%2==0
    dx,dy=b[0]-a[0],b[1]-a[1]
    total=F(0)
    for i in range(n+1):
        s=F(i,n)
        t,g=(s*s,2*s) if reparameterize else (s,1)
        p,q=field(a[0]+t*dx,a[1]+t*dy)
        v=(p*dx+q*dy)*g
        total+=(1 if i in (0,n) else 4 if i%2 else 2)*v
    return total/F(3*n)

def work(field,points,**kw):
    return sum(segment(field,a,b,**kw) for a,b in zip(points,points[1:]))

def run():
    assert phi(*B)-phi(*A)==9
    assert [work(conservative,path) for path in [LOW,HIGH]]==[9,9]
    assert [segment(conservative,a,b) for a,b in zip(LOW,LOW[1:])]==[4,5]
    assert [segment(conservative,a,b) for a,b in zip(HIGH,HIGH[1:])]==[3,6]
    print("PASS distinct segment budgets with a shared potential difference")
    assert work(rotational,LOW)==2 and work(rotational,HIGH)==-2
    loop=LOW+HIGH[-2::-1]
    assert work(rotational,loop)==4
    assert work(rotational,loop[::-1])==-4
    print("PASS rotational path dependence and oriented rectangle")
    for field in [conservative,rotational]:
        for path in [LOW,HIGH,[A,B]]:
            ref=work(field,path,n=2)
            assert work(field,path,reparameterize=True)==ref
            assert work(field,path[::-1])==-ref
            assert work(field,path+[path[-2],path[-1]])==ref
    print("PASS clock reparameterization, reversal and a backtrack")
    assert work(rotational,[A,B])==0 and work(rotational,LOW)!=0
    assert sum(abs(segment(rotational,a,b)) for a,b in zip(loop,loop[1:]))==4
    assert sum(abs(segment(rotational,a,b)) for a,b in zip(LOW+LOW[-2::-1],
                                                           (LOW+LOW[-2::-1])[1:]))==4
    assert work(rotational,LOW+LOW[-2::-1])==0
    print("PASS force norm, net signed work and segment magnitudes differ")
    # Timed force (tau,0), same path x(tau) from zero to one with two timings.
    time_direct=F(1,2) # integral tau
    time_accelerated=F(2,3) # integral 2*tau^2
    def midpoint_polynomial_simpson(g):
        return (g(F(0))+4*g(F(1,2))+g(F(1)))/6
    assert midpoint_polynomial_simpson(lambda tau:tau)==time_direct
    assert midpoint_polynomial_simpson(lambda tau:tau*2*tau)==time_accelerated
    assert time_direct!=time_accelerated
    print("PASS a changed physical force clock is not pure reparameterization")
    # Sign convention: a conservative mechanical force is -grad U, U=-phi.
    energy=lambda p:-phi(*p)
    assert work(conservative,HIGH)==-(energy(B)-energy(A))
    assert work(conservative,loop)==0
    print("PASS mechanical potential sign and closed conservative loop")
if __name__=="__main__":
    run()

