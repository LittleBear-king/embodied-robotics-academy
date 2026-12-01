"""Synthetic parabola contact: symmetric KKT, sample release, normal impulse."""
import sys
import unittest


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def solve(a,b):
    n=len(b)
    m=[list(row)+[r] for row,r in zip(a,b)]
    for i in range(n):
        k=max(range(i,n),key=lambda j: abs(m[j][i]))
        if abs(m[k][i])<1e-12:
            raise ValueError("redundant or singular constraint system")
        m[i],m[k]=m[k],m[i]
        pivot=m[i][i]
        m[i]=[x/pivot for x in m[i]]
        for j in range(n):
            if j!=i:
                factor=m[j][i]
                m[j]=[x-factor*y for x,y in zip(m[j],m[i])]
    return tuple(row[-1] for row in m)


def saddle(m,j,tau,beta):
    n=len(m)
    upper=tuple(tuple(row)+tuple(-r[i] for r in j) for i,row in enumerate(m))
    lower=tuple(tuple(-x for x in row)+(0.,)*len(j) for row in j)
    result=solve(upper+lower,tuple(tau)+tuple(beta))
    return result[:n],result[n:]


M=((2.,0.),(0.,2.))


def constraint(q,v):
    x,y=q
    return y-.5*x*x,(-x,1.),-v[0]**2


def local_mode(q,v,tau):
    gap,j,beta=constraint(q,v)
    free=solve(M,tau)
    if gap < -1e-9:
        raise ValueError("penetration outside acceleration mode")
    if gap>1e-9 or dot(j,v)>1e-9:
        return free,0.,"free"
    if dot(j,v)<-1e-9:
        raise ValueError("incoming impact outside acceleration mode")
    a,l=saddle(M,(j,),tau,(beta,))
    if l[0]<0:
        return free,0.,"release"
    return a,l[0],"active"


def impulse(j,v,e):
    image=solve(M,j)
    incoming=dot(j,v)
    if not 0<=e<=1 or incoming>=0:
        raise ValueError("requires incoming motion and 0<=e<=1")
    p=-(1+e)*incoming/dot(j,image)
    return tuple(x+p*d for x,d in zip(v,image)),p


class Evidence(unittest.TestCase):
    def test_hand_active_and_acceleration_constraint_includes_curvature(self):
        q,v,tau=(.5,.125),(.8,.4),(2.,-19.62)
        a,l,tag=local_mode(q,v,tau)
        self.assertEqual(tag,"active")
        self.assertAlmostEqual(l,17.52)
        self.assertAlmostEqual(a[0],-3.38)
        self.assertAlmostEqual(a[1],-1.05)
        _,j,beta=constraint(q,v)
        self.assertAlmostEqual(dot(j,a)+beta,0.)
        self.assertGreater(abs(dot(j,a)),.6)

    def test_generalized_force_and_zero_instantaneous_work(self):
        q,v,tau=(.5,.125),(.8,.4),(2.,-19.62)
        a,l,_=local_mode(q,v,tau)
        force=(-.5*l,l)
        for row,t,f,m in zip(M,tau,force,v):
            self.assertAlmostEqual(dot(row,a)-t,f)
        self.assertAlmostEqual(dot(force,v),0.)
        # A nonlinear independent finite-gap witness in the virtual direction.
        h=1e-5
        fwd=(q[0]+h*v[0],q[1]+h*v[1])
        back=(q[0]-h*v[0],q[1]-h*v[1])
        gap_delta=(constraint(fwd,v)[0]-constraint(back,v)[0])/(2*h)
        self.assertAlmostEqual(l*gap_delta,dot(force,v),places=9)

    def test_negative_reaction_releases_unilateral_contact(self):
        q,v,tau=(.5,.125),(.8,.4),(0.,4.)
        _,j,beta=constraint(q,v)
        _,l=saddle(M,(j,),tau,(beta,))
        self.assertAlmostEqual(l[0],-2.176)
        a,react,tag=local_mode(q,v,tau)
        self.assertEqual((a,react,tag),((0.,2.),0.,"release"))
        self.assertAlmostEqual(dot(j,a)+beta,1.36)

    def test_redundant_algebra_and_wrong_mode_rejected(self):
        j=(-.5,1.)
        with self.assertRaises(ValueError):
            saddle(M,(j,j),(2.,-19.62),(-.64,-.64))
        with self.assertRaises(ValueError):
            local_mode((.5,.125),(0.,-2.),(0.,-19.62))
        with self.assertRaises(ValueError):
            local_mode((.5,.10),(0.,2.),(0.,-19.62))
        self.assertEqual(local_mode((.5,.2),(0.,0.),(0.,-19.62))[2],"free")

    def test_impact_impulse_and_exact_normal_target(self):
        j,v=(-.5,1.),(0.,-2.)
        nxt,p=impulse(j,v,.25)
        self.assertEqual(nxt,(-1.,0.))
        self.assertAlmostEqual(p,4.)
        self.assertAlmostEqual(dot(j,nxt),-.25*dot(j,v))
        self.assertLess(dot(nxt,nxt),dot(v,v))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        q,v=(.5,.125),(.8,.4)
        for tau in ((2.,-19.62),(0.,4.)):
            a,l,tag=local_mode(q,v,tau)
            _,j,beta=constraint(q,v)
            print(tag,"a",a,"lambda",l,"gap acceleration",dot(j,a)+beta)
    else:
        unittest.main()
