"""Exact rational finite-horizon affine LQ exercise; synthetic only."""
from fractions import Fraction as F
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Stage:
    a: F
    b: F
    f: F
    q: F
    n: F
    r: F


MODEL = (
    Stage(F(1), F(0), F(0), F(2), F(1), F(2)),
    Stage(F(3,4), F(1), F(1,4), F(3), F(-1), F(2)),
    Stage(F(1), F(1,2), F(-1,4), F(2), F(1,2), F(1)),
)
REF = (F(0), F(1), F(2), F(1))
TERMINAL = F(4)


def d(i, st, ref):
    return st.a*ref[i] + st.f - ref[i+1]


def backward(model=MODEL, ref=REF):
    if len(ref) != len(model)+1:
        raise ValueError("reference must include terminal state")
    p,s,c = TERMINAL,F(0),F(0)
    trace = [(p,s,c)]
    policy = []
    for i in reversed(range(len(model))):
        st = model[i]
        a,b,q,n,r = st.a,st.b,st.q,st.n,st.r
        if r <= 0 or q*r < n*n:
            raise ValueError("nonconvex stage in this lesson")
        z = d(i, st, ref)
        hess = r+b*b*p
        cross = n+a*b*p
        grad = b*(p*z+s)
        if hess <= 0:
            raise ValueError("no strictly convex local minimization")
        policy.append((cross/hess,grad/hess))
        p,s,c = (q+a*a*p-cross*cross/hess,
                 a*(p*z+s)-cross*grad/hess,
                 c+p*z*z+2*s*z-grad*grad/hess)
        trace.append((p,s,c))
    return tuple(reversed(policy)),tuple(reversed(trace))


def rollout(initial, actions=None, policy=None, model=MODEL, ref=REF):
    if (actions is None) == (policy is None):
        raise ValueError("select actions or policy")
    x = F(initial)
    cost = F(0)
    states, used = [x], []
    for i, st in enumerate(model):
        e = x-ref[i]
        u = actions[i] if actions is not None else -policy[i][0]*e-policy[i][1]
        used.append(u)
        cost += st.q*e*e + 2*st.n*e*u + st.r*u*u
        x = st.a*x+st.b*u+st.f
        states.append(x)
    cost += TERMINAL*(x-ref[-1])**2
    return cost,tuple(states),tuple(used)


def dense_oracle(initial, model=MODEL, ref=REF):
    """Reconstruct the full quadratic from absolute-coordinate costs only."""
    z = (F(0),)*len(model)
    basis = [tuple(F(int(i==j)) for i in range(len(z))) for j in range(len(z))]
    def cost(u):
        return rollout(initial,actions=u,model=model,ref=ref)[0]
    base = cost(z)
    cp = [cost(u) for u in basis]
    cm = [cost(tuple(-a for a in u)) for u in basis]
    g = [(a-b)/4 for a,b in zip(cp,cm)]
    H = [[(cp[i]+cm[i]-2*base)/2 if i==j else
          (cost(tuple(a+b for a,b in zip(basis[i],basis[j])))-cp[i]-cp[j]+base)/2
          for j in range(len(z))] for i in range(len(z))]
    M = [row+[-v] for row,v in zip(H,g)]
    for i in range(len(z)):
        factor=M[i][i]
        M[i]=[x/factor for x in M[i]]
        for j in range(len(z)):
            if j!=i:
                a=M[j][i]
                M[j]=[x-a*y for x,y in zip(M[j],M[i])]
    return tuple(row[-1] for row in M)


class Tests(unittest.TestCase):
    def test_dense_oracle_and_value_for_multiple_initials(self):
        policy,V=backward()
        p,s,c=V[0]
        for x in map(F,(-2,0,1,3)):
            actual,_,actions=rollout(x,policy=policy)
            self.assertEqual(actions,dense_oracle(x))
            self.assertEqual(actual,p*x*x+2*s*x+c)

    def test_infeasible_reference_is_not_forced(self):
        self.assertEqual(d(0,MODEL[0],REF),-1)
        p,V=backward()
        c,x,u=rollout(0,policy=p)
        self.assertEqual((x[0],x[1],u[0]),(0,0,0))
        self.assertGreater(c,0)
        self.assertEqual(V[0][2],c)
        self.assertNotEqual(p[1][1],0)

    def test_removing_feedforward_costs_more(self):
        full,_=backward()
        no_ff=tuple((k,F(0)) for k,g in full)
        self.assertLess(rollout(0,policy=full)[0],rollout(0,policy=no_ff)[0])

    def test_cross_term_changes_policy(self):
        without=tuple(Stage(a.a,a.b,a.f,a.q,F(0),a.r) for a in MODEL)
        original,_=backward()
        wrong,_=backward(without)
        self.assertNotEqual(original,wrong)
        self.assertLess(rollout(0,policy=original)[0],rollout(0,policy=wrong)[0])

    def test_feasible_reference_removes_affine_term(self):
        _,x,_=rollout(0,actions=(F(0),)*3)
        policy,V=backward(ref=x)
        self.assertTrue(all(g==0 for _,g in policy))
        self.assertTrue(all(s==c==0 for _,s,c in V))
        self.assertEqual(rollout(0,policy=policy,ref=x)[0],0)

    def test_reject_wrong_shape_and_indefinite_cost(self):
        with self.assertRaises(ValueError):
            backward(ref=REF[:-1])
        with self.assertRaises(ValueError):
            backward((Stage(F(0),F(1),F(0),F(1),F(2),F(1)),), (F(0),F(0)))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        policy,V=backward()
        print("reference defect:",[d(i,a,REF) for i,a in enumerate(MODEL)])
        for i,((k,g),v) in enumerate(zip(policy,V)):
            print(i,"feedback",k,"feedforward",g,"value model",v)
        print("optimal",rollout(0,policy=policy))
        print("no feedforward", rollout(0,policy=tuple((k,F(0)) for k,_ in policy)))
        print("independent optimum controls",dense_oracle(0))
    else:
        unittest.main()
