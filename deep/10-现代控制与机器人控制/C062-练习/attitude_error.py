"""Rigid orientation only, no actuator, network, or device."""
import math
import sys
import unittest

I=(1.,0.,0.,0.)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def scale(k,v):
    return tuple(k*x for x in v)


def normalize(q):
    if not all(map(math.isfinite,q)):
        raise ValueError("invalid quaternion")
    n=math.sqrt(dot(q,q))
    if not n>1e-12:
        raise ValueError("quaternion norm too small")
    return scale(1/n,q)


def product(a,b):
    w,x,y,z=a
    h,i,j,k=b
    return (w*h-x*i-y*j-z*k,w*i+x*h+y*k-z*j,
            w*j-x*k+y*h+z*i,w*k+x*j-y*i+z*h)


def conjugate(q):
    return q[0],-q[1],-q[2],-q[3]


def axis_angle(axis,a):
    return (math.cos(a/2),*scale(math.sin(a/2),axis))


def principal(q):
    q=normalize(q)
    # At exact half turn use a deterministic tie, not continuity.
    chosen=next((v for v in q if v!=0),1)
    return q if chosen>=0 else scale(-1,q)


def logvec(q):
    w,*v=principal(q)
    length=math.sqrt(dot(v,v))
    ratio=2 if length<1e-10 else 2*math.atan2(length,w)/length
    return scale(ratio,v)


def lift(previous,new):
    new=normalize(new)
    return new if dot(previous,new)>=0 else scale(-1,new)


def body_error(q,q_goal):
    return logvec(product(conjugate(normalize(q)),normalize(q_goal)))


def spatial_error(q,q_goal):
    return logvec(product(normalize(q_goal),conjugate(normalize(q))))


def expvec(v):
    a=math.sqrt(dot(v,v))
    return I if a==0 else axis_angle(scale(1/a,v),a)


def update_body(q,goal,alpha):
    return normalize(product(normalize(q),expvec(scale(alpha,body_error(q,goal)))))


class Evidence(unittest.TestCase):
    def test_double_cover_and_zero_norm_reject(self):
        a=axis_angle((0,0,1),1.2)
        for s in (-1,1):
            for t in (-1,1):
                self.assertAlmostEqual(math.sqrt(dot(e:=body_error(scale(s,I),scale(t,a)),e)),1.2)
        self.assertEqual(body_error(a,scale(-1,a)),(0,0,0))
        with self.assertRaises(ValueError):
            normalize((0,0,0,0))

    def test_noncommuting_body_and_world_independent_axes(self):
        current=axis_angle((1,0,0),math.pi/2)
        goal=product(current,axis_angle((0,1,0),.4))
        for got,want in ((body_error(current,goal),(0,.4,0)),
                         (spatial_error(current,goal),(0,0,.4))):
            for a,b in zip(got,want,strict=True):
                self.assertAlmostEqual(a,b)

    def test_principal_branch_jump_and_continuous_representative(self):
        before=axis_angle((0,0,1),math.pi-.001)
        after=axis_angle((0,0,1),math.pi+.001)
        self.assertGreater(dot(lift(before,scale(-1,after)),before),.999)
        self.assertGreater(logvec(before)[2],3.)
        self.assertLess(logvec(after)[2],-3.)
        self.assertEqual(logvec((0,0,0,-1)),logvec((0,0,0,1)))

    def test_fixed_goal_geometric_reduction_and_sign_invariance(self):
        q=axis_angle((1,0,0),.3)
        goal=product(q,axis_angle((0,1,0),1.4))
        for k in range(1,9):
            q=update_body(q,scale((-1)**k,goal),.25)
            e=body_error(q,goal)
            self.assertAlmostEqual(math.sqrt(dot(e,e)),1.4*.75**k)

    def test_near_identity_log_small_angle(self):
        v=body_error(I,axis_angle((0,1,0),1e-12))
        self.assertAlmostEqual(v[1]/1e-12,1.)
        self.assertEqual((v[0],v[2]),(0.,0.))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for eps in (-.001,0,.001):
            print(eps,logvec(axis_angle((0,0,1),math.pi+eps)))
    else:
        unittest.main()
