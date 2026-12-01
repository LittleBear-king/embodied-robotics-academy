"""Local planar point-to-line degeneracy fixture; no scan, robot or network."""
import argparse
import math
import unittest
import numpy as np

LENGTH=2.0
TRUTH=np.array([.025,-.080,LENGTH*.015])
TOL=1e-10


def wall(normal_deg,t_samples=(-3.,-1.,1.,3.)):
    a=math.radians(normal_deg)
    n=np.array([math.cos(a),math.sin(a)])
    t=np.array([-n[1],n[0]])
    return [(2*n+s*t,n) for s in t_samples]


LONG=wall(0)+wall(0,(-7.,-5.,5.,7.))
CORNER=wall(0)+wall(90)
SHALLOW=wall(0)+wall(5)
HOLDOUT=[(np.array([2.,1.]),np.array([0.,1.]))]


def design(pairs,length=LENGTH):
    if length<=0:
        raise ValueError("positive angle length needed")
    return np.array([[n[0],n[1],(-n[0]*p[1]+n[1]*p[0])/length] for p,n in pairs])


def weighted(J, sigma=None):
    if sigma is None:
        return J
    sig=np.asarray(sigma,dtype=float)
    if sig.shape!=(len(J),) or not np.all(np.isfinite(sig)) or np.any(sig<=0):
        raise ValueError("positive finite per-row standard deviations needed")
    return J/sig[:,None]


def metrics(J,sigma=None):
    _,s,vh=np.linalg.svd(weighted(J,sigma),full_matrices=False)
    rank=int(np.count_nonzero(s>TOL*s[0]))
    return s,vh[-1],rank,math.inf if rank< J.shape[1] else s[0]/s[-1]


def solve(J,y,sigma=None):
    _,_,rank,_=metrics(J,sigma)
    if rank<J.shape[1]:
        raise ValueError("local information deficient; not a unique correction")
    yw=np.asarray(y) if sigma is None else np.asarray(y)/np.asarray(sigma)
    return np.linalg.lstsq(weighted(J,sigma),yw,rcond=None)[0]


def exact_readout(pairs, z, length=LENGTH):
    x,y,v=z
    a=v/length
    rot=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    return np.array([n@(rot@p+np.array([x,y])-p) for p,n in pairs])


class Checks(unittest.TestCase):
    def test_rows_and_finite_difference(self):
        for pairs in (LONG,CORNER,HOLDOUT):
            d=design(pairs)
            h=1e-5
            numeric=np.column_stack([(exact_readout(pairs,e)-exact_readout(pairs,-e))/(2*h)
                                     for e in np.eye(3)*h])
            np.testing.assert_allclose(d,numeric,atol=1e-10)

    def test_wall_has_null_not_repaired_by_distant_points(self):
        J=design(LONG)
        s,v,rank,cond=metrics(J)
        self.assertEqual(rank,2)
        self.assertTrue(math.isinf(cond))
        np.testing.assert_allclose(abs(v),[0,1,0],atol=1e-12)
        np.testing.assert_allclose(J@TRUTH,J@np.array([TRUTH[0],0,TRUTH[2]]),atol=1e-13)
        with self.assertRaisesRegex(ValueError,"deficient"):
            solve(J,J@TRUTH)

    def test_corner_and_independent_holdout(self):
        J=design(CORNER)
        np.testing.assert_allclose(J.T@J,np.diag([4,4,10]),atol=1e-12)
        out=solve(J,J@TRUTH)
        np.testing.assert_allclose(out,TRUTH,atol=1e-12)
        wrong=TRUTH.copy(); wrong[1]=0
        self.assertAlmostEqual(float((design(HOLDOUT)@(wrong-TRUTH))[0]),.08)
        self.assertAlmostEqual(float((design(HOLDOUT)@(out-TRUTH))[0]),0)

    def test_nearly_parallel_geometry_and_noisy_corner(self):
        _,v,rank,c=metrics(design(SHALLOW))
        self.assertEqual(rank,3)
        self.assertGreater(c,20)
        self.assertGreater(abs(v[1]),.99)
        _,v,rank,c=metrics(design(CORNER),[1]*4+[20]*4)
        self.assertEqual(rank,3)
        self.assertGreater(c,20)
        self.assertGreater(abs(v[1]),.99)

    def test_weight_consistency_and_residual_injection(self):
        J=design(CORNER)
        y=J@TRUTH
        y[-4:]+=.12
        unweighted=solve(J,y)
        weighted_result=solve(J,y,[1]*4+[20]*4)
        # The horizontal-wall constant bias is exactly in that only direction's column.
        self.assertAlmostEqual(unweighted[1]-TRUTH[1],.12)
        self.assertAlmostEqual(weighted_result[1]-TRUTH[1],.12)
        self.assertAlmostEqual(float((design(HOLDOUT)@(weighted_result-TRUTH))[0]),.12)

    def test_invalid_noise_and_scale(self):
        with self.assertRaises(ValueError):
            metrics(design(CORNER),[1]*7+[0])
        with self.assertRaises(ValueError):
            design(CORNER,length=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test:
        unittest.main(argv=["wall_rank.py"],verbosity=2)
    else:
        for label,rows,noise in (("long-wall",LONG,None),("corner",CORNER,None),
                                 ("shallow",SHALLOW,None),("noisy-corner",CORNER,[1]*4+[20]*4)):
            s,v,rank,cond=metrics(design(rows),noise)
            print(label,"singular",s,"rank",rank,"condition",cond,"weak dir",v)
        print("held-out tangential zero-candidate excess",
              float((design(HOLDOUT)@(np.array([TRUTH[0],0,TRUTH[2]])-TRUTH))[0]))
