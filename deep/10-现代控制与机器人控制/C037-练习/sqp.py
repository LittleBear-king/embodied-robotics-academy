"""Synthetic scalar equality SQP and merit backtracking."""
from fractions import Fraction as F
import unittest

TARGET=F(4,5)
MU=F(30)
ETA=F(1,10)


def cost(x):
    return (x-TARGET)**2/2


def con(x):
    return x*x-1


def qp(x):
    if x==0:
        raise ValueError("infeasible linearized subproblem")
    d=-con(x)/(2*x)
    lm=-(x-TARGET+d)/(2*x)
    return d,lm


def merit(x):
    return cost(x)+MU*abs(con(x))


def slope(x,d):
    # D |c| is sign(c)*c'd away from zero, |c'd| at zero.
    c=con(x)
    dc=2*x*d
    return (x-TARGET)*d+MU*(dc if c>0 else -dc if c<0 else abs(dc))


def search(x,d,steps=12):
    derivative=slope(x,d)
    if derivative>=0:
        return None,()
    tries=[]
    for j in range(steps):
        a=F(1,2**j)
        v=merit(x+a*d)
        bound=merit(x)+ETA*a*derivative
        tries.append((a,v,bound,v<=bound))
        if v<=bound:
            return a,tuple(tries)
    return None,tuple(tries)


def terminal_residual(x,lm):
    return abs(con(x)),abs(x-TARGET+2*x*lm)


def run(x=F(1,10),max_iter=12,tol=F(1,10**10),trial_budget=12):
    log=[]
    for _ in range(max_iter):
        try:
            d,lm=qp(x)
        except ValueError:
            return "LINEARIZED_INFEASIBLE",x,tuple(log)
        r=terminal_residual(x,lm)
        if max(r)<=tol:
            return "LOCAL_KKT",x,tuple(log)
        a,trials=search(x,d,steps=trial_budget)
        log.append((x,d,lm,a,trials))
        if a is None:
            return "LINE_SEARCH_BLOCKED",x,tuple(log)
        x+=a*d
    return "ITERATION_LIMIT",x,tuple(log)


class Tests(unittest.TestCase):
    def test_hand_first_qp(self):
        x=F(1,10)
        self.assertEqual(qp(x),(F(99,20),-F(85,4)))
        d,lm=qp(x)
        self.assertEqual(con(x)+2*x*d,0)
        self.assertEqual(x-TARGET+d+2*x*lm,0)
        self.assertGreater(merit(x+d),merit(x))

    def test_hand_step_and_second_qp(self):
        x=F(1,10)
        a,trials=search(x,qp(x)[0])
        self.assertEqual([(r[0],r[3]) for r in trials],
                         [(1,False),(F(1,2),False),(F(1,4),True)])
        x1=x+a*qp(x)[0]
        self.assertEqual(x1,F(107,80))
        self.assertEqual(qp(x1),(-F(5049,17120),-F(4153,45796)))
        a,trials=search(x1,qp(x1)[0])
        self.assertEqual(a,1)
        self.assertEqual(x1+a*qp(x1)[0],F(17849,17120))

    def test_failure_and_budget_dont_mean_convergence(self):
        x=F(1,10)
        self.assertIsNone(search(x,qp(x)[0],steps=1)[0])
        self.assertEqual(run(trial_budget=1)[:2],("LINE_SEARCH_BLOCKED",x))
        self.assertEqual(run(max_iter=1)[0],"ITERATION_LIMIT")
        self.assertEqual(run(F(0))[0],"LINEARIZED_INFEASIBLE")

    def test_predicted_zero_vs_actual_squared_residual(self):
        for x in (F(1,10),F(107,80)):
            d,_=qp(x)
            self.assertEqual(con(x)+2*x*d,0)
            self.assertEqual(con(x+d),d*d)

    def test_final_certificate_checked_at_published_state(self):
        status,x,log=run()
        self.assertEqual(status,"LOCAL_KKT")
        self.assertTrue(all(old+a*d>0 for old,d,_,a,_ in log))
        d,lm=qp(x)
        self.assertLessEqual(max(terminal_residual(x,lm)),F(1,10**10))
        self.assertLess(abs(x-1),F(1,10**10))
        self.assertEqual(cost(-F(1))-cost(F(1)),F(8,5))

    def test_second_basin_not_globally_optimal(self):
        status,x,_=run(-F(1,2))
        self.assertEqual(status,"LOCAL_KKT")
        self.assertLess(abs(x+1),F(1,10**10))
        self.assertGreater(cost(x),cost(F(1)))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        status,x,log=run()
        for old,d,lm,a,trials in log:
            print("x",float(old),"d",float(d),"lambda",float(lm),"step",a,
                  "trials",[(t,float(v),float(bound),ok) for t,v,bound,ok in trials])
        print(status, float(x),"residual",tuple(map(float,terminal_residual(x,qp(x)[1]))))
    else:
        unittest.main()
