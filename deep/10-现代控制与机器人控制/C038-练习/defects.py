"""Exact midpoint and independent dense rollout for synthetic scalar models."""
from fractions import Fraction as F
import unittest


def midpoint_defect(f,t0,t1,x0,x1,u0=F(0),u1=F(0)):
    if t1<=t0:
        raise ValueError("positive segment length required")
    return x1-x0-(t1-t0)*f((t0+t1)/2,(x0+x1)/2,(u0+u1)/2)


def squared_time(t,x,u):
    return t*t


def arch(t):
    return t*(1-t)*(t-F(1,2))**2


def arch_dynamics(t,x,u):
    return -4*t**3+6*t*t-F(5,2)*t+F(1,4)


def rk4(f,t,x,h,u):
    k1=f(t,x,u)
    k2=f(t+h/2,x+h*k1/2,u)
    k3=f(t+h/2,x+h*k2/2,u)
    k4=f(t+h,x+h*k3,u)
    return x+h*(k1+2*k2+2*k3+k4)/6


def rollout(f,n,u=F(0)):
    if type(n) is not int or n<1:
        raise ValueError("positive grid required")
    h=F(1,n)
    x=F(0)
    path=[(F(0),x)]
    for i in range(n):
        x=rk4(f,i*h,x,h,u)
        path.append(((i+1)*h,x))
    return tuple(path)


def midpoint_nodes_for_time_square(n):
    dt=F(1,n)
    path=[(F(0),F(0))]
    for i in range(n):
        a,b=i*dt,(i+1)*dt
        path.append((b,path[-1][1]+dt*squared_time((a+b)/2,0,0)))
    return tuple(path)


def dense_witness(path, upper):
    return max(path,key=lambda row: row[1]-upper)


def certified_sample_margin(path, upper, lipschitz):
    """Sufficient bound drawing on a separately supplied derivative bound."""
    if len(path)<2 or lipschitz<0:
        raise ValueError("insufficient schedule or invalid bound")
    h=max(b[0]-a[0] for a,b in zip(path,path[1:]))
    if any(b[0]<=a[0] for a,b in zip(path,path[1:])):
        raise ValueError("strictly increasing time required")
    return max(x-upper for _,x in path)+lipschitz*h/2


class Checks(unittest.TestCase):
    def test_zero_defect_is_not_zero_model_error(self):
        a,b=F(0),F(1)
        self.assertEqual(midpoint_defect(squared_time,a,b,a,F(1,4)),0)
        self.assertEqual(midpoint_defect(squared_time,a,b,a,F(1,3)),F(1,12))
        self.assertEqual(rollout(squared_time,7)[-1][1],F(1,3))

    def test_refinement_has_independent_quadrature_oracle(self):
        for n in (1,2,4,8):
            q=midpoint_nodes_for_time_square(n)
            self.assertTrue(all(midpoint_defect(squared_time,a,b,x,y)==0
                                for (a,x),(b,y) in zip(q,q[1:])))
            self.assertEqual(F(1,3)-q[-1][1],F(1,12*n*n))

    def test_dense_crossing_hidden_at_both_endpoints_and_midpoint(self):
        self.assertTrue(all(arch(t)==0 for t in (0,F(1,2),1)))
        self.assertEqual(midpoint_defect(arch_dynamics,F(0),F(1),F(0),F(0)),0)
        upper=F(1,100)
        path=rollout(arch_dynamics,32)
        self.assertTrue(all(x==arch(t) for t,x in path))
        self.assertEqual(arch(F(1,4)),F(3,256))
        t,x=dense_witness(path,upper)
        self.assertTrue(0<t<1)
        self.assertGreater(x,upper)

    def test_dense_grid_cannot_certify_without_margin(self):
        sparse=rollout(arch_dynamics,2)
        self.assertTrue(all(x<=F(1,100) for _,x in sparse))
        self.assertGreater(certified_sample_margin(sparse,F(1,100),F(1,2)),0)
        dense=rollout(arch_dynamics,128)
        self.assertLess(certified_sample_margin(dense,F(1,50),F(1,2)),0)

    def test_invalid_schedule(self):
        for a,b in ((1,0),(1,1)):
            with self.assertRaises(ValueError):
                midpoint_defect(arch_dynamics,a,b,0,0)
        with self.assertRaises(ValueError):
            rollout(arch_dynamics,0)


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for n in (1,2,4,8):
            t,x=midpoint_nodes_for_time_square(n)[-1]
            print("time-square",n,"midpoint end",x,"full rollout",F(1,3),"error",F(1,3)-x)
        t,x=dense_witness(rollout(arch_dynamics,32),F(1,100))
        print("arch endpoints/midpoint", [arch(F(t,2)) for t in (0,1,2)])
        print("dense witness",t,x,"violates by",x-F(1,100))
    else:
        unittest.main()
