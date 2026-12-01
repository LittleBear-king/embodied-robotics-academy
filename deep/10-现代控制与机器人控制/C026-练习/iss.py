"""Independent deterministic checks for scalar ISS and two-state feedback."""
import math
import unittest

SCHEDULE = ((2., .4), (3., -.3), (3., .2), (6., 0.))


def exact_scalar(x, u, t):
    return x*math.exp(-2*t) - 1.5*u*math.expm1(-2*t)


def rk4(f, x, dt):
    def add(k, fac):
        return tuple(a+fac*b for a,b in zip(x,k))
    a=f(x)
    b=f(add(a,dt/2))
    c=f(add(b,dt/2))
    d=f(add(c,dt))
    return tuple(z+dt*(w+2*v+2*u+y)/6 for z,w,v,u,y in zip(x,a,b,c,d))


def scalar_trace(x0):
    x, t, seen, num = x0, 0., 0., (x0,)
    for span,u in SCHEDULE:
        start=x
        seen=max(seen,abs(u))
        for i in range(1,round(span/.01)+1):
            h=i*.01
            x=exact_scalar(start,u,h)
            num=rk4(lambda s:(-2*s[0]+3*u,),num,.01)
            yield t+h,x,seen,num[0]
        t+=span


def feedback(a,b,x=(1.,0.),d=(0.,0.),h=.01,n=1000):
    def f(v):
        return -v[0]+a*v[1]+d[0], -v[1]+b*v[0]+d[1]
    for i in range(n+1):
        yield i*h,x
        if i<n:
            x=rk4(f,x,h)


def end(*args,**kwargs):
    return list(feedback(*args,**kwargs))[-1][1]


class Tests(unittest.TestCase):
    def test_input_to_state_exact_bound_and_independent_integrator(self):
        x0=.2
        for t,x,u,num in scalar_trace(x0):
            e=math.exp(-2*t)
            self.assertLessEqual(abs(x),e*abs(x0)+1.5*(1-e)*u+1e-12)
            self.assertAlmostEqual(x,num,places=8)
        self.assertLess(abs(x),2e-6)

    def test_persistent_disturbance_yields_nonzero_target(self):
        self.assertAlmostEqual(exact_scalar(.2,.4,12.),.6,places=8)
        self.assertAlmostEqual(exact_scalar(.2,-.4,12.),-.6,places=8)

    def test_contracting_loop_and_constant_input_balance(self):
        a,b=.4,.5
        d=(.1,-.2)
        for t,x in feedback(a,b,d=d):
            e=math.exp(-.5*t)
            self.assertLessEqual(max(map(abs,x)),e+.4*(1-e)+1e-10)
        expected=((d[0]+a*d[1])/(1-a*b),(b*d[0]+d[1])/(1-a*b))
        self.assertLess(math.dist(end(a,b,d=d,n=3000),expected),1e-6)

    def test_isolated_iss_does_not_imply_interconnection(self):
        a,b=2.,1.
        lam=-1+math.sqrt(a*b)
        x0=(math.sqrt(a),math.sqrt(b))
        out=end(a,b,x=x0)
        self.assertGreater(out[1],60.)
        self.assertLess(math.dist(out,tuple(v*math.exp(10*lam) for v in x0)),1e-7)

    def test_equality_permits_nondecay(self):
        self.assertEqual(end(1.,1.,x=(1.,1.)),(1.,1.))

    def test_larger_absolute_product_can_be_stable(self):
        out=end(2.,-1.,x=(1.,0.))
        ref=(math.exp(-10)*math.cos(math.sqrt(2)*10),
             -math.exp(-10)*math.sin(math.sqrt(2)*10)/math.sqrt(2))
        self.assertLess(math.dist(out,ref),1e-10)
        self.assertLess(math.hypot(*out),5e-5)


def demo():
    items=list(scalar_trace(.2))
    for sec in (2.,5.,8.,14.):
        t,x,u,num=min(items,key=lambda item:abs(item[0]-sec))
        print(f"scalar t={t:g}: x={x:+.9f}, seen_u={u:.2f}, method_delta={abs(x-num):.2g}")
    for a,b,x,d in ((.4,.5,(1.,0.),(.1,-.2)),(2.,1.,(2**.5,1.),(0.,0.)),
                    (1.,1.,(1.,1.),(0.,0.)),(2.,-1.,(1.,0.),(0.,0.))):
        print(f"a={a:g} b={b:g} |ab|={abs(a*b):g} T=10 x={end(a,b,x=x,d=d)}")


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        demo()
    else:
        unittest.main()
