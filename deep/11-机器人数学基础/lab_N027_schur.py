"""Exact scalar landmark elimination; synthetic data, standard library only."""
from fractions import Fraction as Q
import unittest


OBS = ((0, 2, 2, 2), (1, 2, -3, 3), (0, 1, 4, 4))


def normal(edges):
    h = [[Q(0) for j in range(3)] for i in range(3)]
    g, c = [Q(0)] * 3, Q(0)
    for i, j, z, w in edges:
        if w <= 0 or i == j:
            raise ValueError("expected positive weight and distinct endpoints")
        c += w*z*z
        for r, sign in ((i,-1), (j,1)):
            g[r] += sign*w*z
            for s, sign2 in ((i,-1), (j,1)):
                h[r][s] += sign*sign2*w
    return h,g,c


def eliminate_l(h,g,c):
    p = h[2][2]
    if p <= 0:
        raise ValueError("landmark pivot not positive")
    s = [[h[i][j] - h[i][2]*h[2][j]/p for j in range(2)] for i in range(2)]
    t = [g[i]-h[i][2]*g[2]/p for i in range(2)]
    return s,t,c-g[2]**2/p


def fit(edges, anchor=None):
    h,g,c = normal(edges)
    s,t,c_red = eliminate_l(h,g,c)
    if anchor is None:
        raise ValueError("global translation is not fixed")
    x = (Q(anchor), (t[1]-s[1][0]*Q(anchor))/s[1][1])
    l = (g[2]-sum(h[2][i]*x[i] for i in range(2)))/h[2][2]
    return x+(l,),s,t,c_red


def profiled_pair(x1,x2,z1,z2,w1,w2):
    # Independent completion-of-squares oracle; no use of normal matrices.
    a,b = x1+z1,x2+z2
    return (w1*a+w2*b)/(w1+w2), Q(w1*w2,w1+w2)*(a-b)**2


def truth_sse(edges,x):
    return sum(w*(x[j]-x[i]-z)**2 for i,j,z,w in edges)


class Lab(unittest.TestCase):
    def test_pair_creates_effective_pose_edge(self):
        h,g,c = normal(OBS[:2])
        s,t,k = eliminate_l(h,g,c)
        self.assertEqual(s, [[Q(6,5),Q(-6,5)],[Q(-6,5),Q(6,5)]])
        self.assertEqual(t,[-6,6])
        self.assertEqual(k,30)
        self.assertEqual(fit(OBS[:2],0)[0],(0,5,2))

    def test_joint_and_profile_values_agree_off_optimum(self):
        h,g,c = normal(OBS)
        s,t,k = eliminate_l(h,g,c)
        for a,b in ((1,1),(-3,11),(0,4),(0,Q(55,13))):
            l,v = profiled_pair(Q(a),Q(b),2,-3,2,3)
            x = (a,b)
            quad = sum(x[i]*s[i][j]*x[j] for i in range(2) for j in range(2))
            quad -= 2*sum(t[i]*x[i] for i in range(2))
            self.assertEqual(k+quad, v+4*(b-a-4)**2)
            self.assertEqual(k+quad,truth_sse(OBS,(a,b,l)))

    def test_conflict_exact_solution_and_full_stationarity(self):
        ans,_,_,_ = fit(OBS,0)
        self.assertEqual(ans,(0,Q(55,13),Q(20,13)))
        self.assertEqual(truth_sse(OBS,ans),Q(12,13))
        h,g,_ = normal(OBS)
        self.assertEqual([sum(y*x for y,x in zip(row,ans)) for row in h],g)

    def test_gauge_shift_is_not_an_observation(self):
        h,g,c = normal(OBS)
        s,t,_ = eliminate_l(h,g,c)
        self.assertEqual([sum(row) for row in s],[0,0])
        self.assertEqual(sum(t),0)
        self.assertEqual(tuple(b-a for a,b in zip(fit(OBS,0)[0],fit(OBS,9)[0])),(9,9,9))
        with self.assertRaisesRegex(ValueError,"translation"):
            fit(OBS)

    def test_unit_conversion_preserves_cost(self):
        cm = ((i,j,Q(100)*z,Q(w,10000)) for i,j,z,w in OBS)
        cm = tuple(cm)
        a,*_ = fit(OBS,0)
        b,*_ = fit(cm,0)
        self.assertEqual(tuple(100*v for v in a),b)
        self.assertEqual(truth_sse(OBS,a),truth_sse(cm,b))
        wrong = tuple((i,j,z,w*10000) for i,j,z,w in cm)
        self.assertEqual(truth_sse(wrong,b),10000*truth_sse(cm,b))

    def test_disconnected_landmark_reject_and_single_leaf_has_no_pose_information(self):
        with self.assertRaisesRegex(ValueError,"pivot"):
            eliminate_l(*normal(((0,1,4,4),)))
        s,t,k = eliminate_l(*normal(OBS[:1]))
        self.assertEqual((s,t,k),([[0,0],[0,0]],[0,0],0))


if __name__ == "__main__":
    for label,edges in (("through landmark",OBS[:2]),("inconsistent direct edge",OBS)):
        a,s,t,k=fit(edges,0)
        print(label, "S", s, "rhs", t, "offset", k, "xyz", a,
              "sse", truth_sse(edges,a), flush=True)
    unittest.main(verbosity=2)
