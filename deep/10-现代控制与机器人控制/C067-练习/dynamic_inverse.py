"""Synthetic exact and damped dynamic inverse, standard library only."""
import sys
import unittest


def t(a):
    return tuple(zip(*a))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mv(a,v):
    return tuple(dot(row,v) for row in a)


def mat(a,b):
    return tuple(tuple(dot(row,col) for col in t(b)) for row in a)


def solve(a,b):
    if len(a)==1:
        if a[0][0]<=0:
            raise ValueError("positive task metric required")
        return (b[0]/a[0][0],)
    (w,x),(y,z)=a
    pivot=z-y*x/w if w>0 else 0.
    if pivot<=0:
        raise ValueError("positive task metric required")
    second=(b[1]-y*b[0]/w)/pivot
    return ((b[0]-x*second)/w,second)


def cols_solve(a,b):
    return t(tuple(solve(a,col) for col in t(b)))


def task(j,m,lam=0.):
    if lam<0:
        raise ValueError("nonnegative damping")
    x=cols_solve(m,t(j))
    g=mat(j,x)
    h=tuple(tuple(v+(lam*lam if i==k else 0.) for k,v in enumerate(row))
            for i,row in enumerate(g))
    eye=tuple(tuple(float(i==k) for k in range(len(g))) for i in range(len(g)))
    regular_inv=cols_solve(h,eye)
    jbar=mat(x,regular_inv)
    pj=mat(jbar,j)
    n=tuple(tuple(float(i==k)-v for k,v in enumerate(row)) for i,row in enumerate(pj))
    return regular_inv,jbar,n


class Evidence(unittest.TestCase):
    def test_hand_weighted_minimum_and_exact_velocity(self):
        j,m=((1.,2.),),((2.,1.),(1.,3.))
        inertia,jbar,n=task(j,m)
        self.assertAlmostEqual(inertia[0][0],5./7)
        for a,b in zip(mv(jbar,(1.,)),(1./7,3./7)):
            self.assertAlmostEqual(a,b)
        v=mv(jbar,(1.,))
        self.assertAlmostEqual(mv(j,v)[0],1.)
        energy=dot(v,mv(m,v))
        for y in (-.4,.0,.4,.6):
            candidate=(1-2*y,y)
            self.assertGreater(dot(candidate,mv(m,candidate)),energy)
        self.assertAlmostEqual(dot(mv(m,v),(-2.,1.)),0.)
        self.assertAlmostEqual(mv(j,mv(n,(.7,1.1)))[0],0.)

    def test_transpose_force_null_dynamic_not_euclidean(self):
        j,m=((1.,2.),),((2.,1.),(1.,3.))
        _,_,n=task(j,m)
        tau=mv(t(n),(1.,-1.))
        self.assertAlmostEqual(mv(j,solve(m,tau))[0],0.)
        self.assertAlmostEqual(mv(j,tau)[0],3./7)
        euclidean_n=((.8,-.4),(-.4,.2))
        self.assertAlmostEqual(mv(j,solve(m,mv(euclidean_n,(1.,-1.))))[0],-.12)

    def test_near_singular_damping_cost_independent_axis_formula(self):
        j,m=((1.,0.),(0.,.01)),((2.,0.),(0.,3.))
        l0,k0,n0=task(j,m)
        ld,kd,nd=task(j,m,lam=.1)
        self.assertAlmostEqual(l0[1][1],30000.)
        self.assertAlmostEqual(mv(k0,(0.,1.))[1],100.)
        self.assertAlmostEqual(mv(kd,(0.,1.))[1],100./301)
        self.assertAlmostEqual(mv(j,mv(kd,(0.,1.)))[1],1./301)
        self.assertAlmostEqual(mv(j,solve(m,mv(t(nd),(0.,1.))))[1],.01/3*300/301)
        self.assertAlmostEqual(nd[1][1],300/301)
        self.assertNotAlmostEqual(mat(nd,nd)[1][1],nd[1][1])
        self.assertAlmostEqual(n0[1][1],0.)

    def test_exact_rank_defect_rejected_but_damping_not_recovering_task(self):
        j,m=((1.,0.),(0.,0.)),((2.,0.),(0.,3.))
        with self.assertRaises(ValueError):
            task(j,m)
        _,jb,_=task(j,m,lam=.1)
        self.assertEqual(mv(j,mv(jb,(0.,1.))),(0.,0.))

    def test_force_acceleration_bias_not_removed_by_inertia(self):
        j,m=((1.,2.),),((2.,1.),(1.,3.))
        lam,_,_=task(j,m)
        target,bias=2.,.3
        tau=mv(t(j),mv(lam,(target-bias,)))
        self.assertAlmostEqual(mv(j,solve(m,tau))[0]+bias,target)
        omitted=mv(t(j),mv(lam,(target,)))
        self.assertAlmostEqual(mv(j,solve(m,omitted))[0]+bias,2.3)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        j,m=((1.,0.),(0.,.01)),((2.,0.),(0.,3.))
        for damp in (0.,.1):
            metric,k,n=task(j,m,damp)
            q=mv(k,(0.,1.))
            print("lambda",damp,"regularized_inverse",metric[1][1],
                  "qdot",q[1],"task achieved",mv(j,q)[1],
                  "null wrench leakage",mv(j,solve(m,mv(t(n),(0.,1.))))[1])
    else:
        unittest.main()
