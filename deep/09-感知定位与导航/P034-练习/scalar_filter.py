"""Synthetic scalar-position Kalman filter driven by a known velocity input."""
from fractions import Fraction as F
from math import sqrt
import argparse
import unittest


def predict(m, p, v, dt, q):
    if min(p, q) < 0 or dt <= 0:
        raise ValueError("invalid covariance or step interval")
    return m + v*dt, p+q


def correct(m, p, z, r):
    if p < 0 or r <= 0:
        raise ValueError("expected nonnegative variance and positive measurement variance")
    if z is None:
        return m,p,None,None
    d=z-m
    k=F(p)/F(p+r)
    return m+k*d,(1-k)**2*p+k*k*r,k,d


VEL=[2,2,1,0,-1,-2,-1,1,2,0,-1,1]
DIST=[0,1,0,-1,0,0,1,0,0,-1,0,1]
ERR=[1,-2,2,-1,1,-2,2,-2,0,2,-1,1]
MISSING={4,8}


def fixture():
    x=F(0)
    out=[]
    for t,(v,d,e) in enumerate(zip(VEL,DIST,ERR),1):
        x+=v+d
        out.append((t,v,x,None if t in MISSING else x+e))
    return out


def replay(rows, q=F(1), r=F(3)):
    m,p,dead=F(0),F(1),F(0)
    outputs=[]
    for t,v,x,z in rows:
        dead+=v
        before,prior=predict(m,p,v,1,q)
        m,p,k,d=correct(before,prior,z,r)
        outputs.append(dict(t=t,v=v,truth=x,observation=z,prediction=before,
                            prior_variance=prior,estimate=m,variance=p,k=k,
                            innovation=d,dead_reckoning=dead))
    return outputs


def rms(rows,key):
    valid=[(r[key]-r["truth"])**2 for r in rows if r[key] is not None]
    return len(valid),sqrt(float(sum(valid)/len(valid)))


class Checks(unittest.TestCase):
    def test_hand_step(self):
        self.assertEqual(predict(F(0),F(1),2,1,1),(2,2))
        self.assertEqual(correct(2,2,3,3),(F(12,5),F(6,5),F(2,5),1))

    def test_second_step_reference(self):
        a,b=replay(fixture()[:2])
        self.assertEqual((b["prediction"],b["prior_variance"]),(F(22,5),F(11,5)))
        self.assertEqual((b["estimate"],b["variance"]),(F(99,26),F(33,26)))

    def test_missing_preserves_prediction_not_previous(self):
        rs=replay(fixture())
        for j in MISSING:
            row=rs[j-1]
            self.assertEqual((row["estimate"],row["variance"]),
                             (row["prediction"],row["prior_variance"]))
            self.assertEqual(row["variance"],rs[j-2]["variance"]+1)
            self.assertIsNone(row["k"])

    def test_common_frames_and_full_comparisons(self):
        rs=replay(fixture())
        valid=[r for r in rs if r["observation"] is not None]
        self.assertEqual(len(valid),10)
        self.assertLess(rms(valid,"estimate")[1],rms(valid,"observation")[1])
        self.assertGreater(rms(valid,"estimate")[1],rms(valid,"dead_reckoning")[1])
        self.assertEqual(rms(rs,"estimate")[0],12)

    def test_gain_and_joseph_identity(self):
        for p in (F(0),F(1,5),F(4),F(14)):
            for r in (F(1,4),F(2),F(5)):
                m,var,k,_=correct(3,p,9,r)
                self.assertEqual(var,(1-k)*p)
                self.assertTrue(F(0)<=k<1 and 3<=m<=9 and 0<=var<=p)

    def test_invalid_contract(self):
        for args in ((0,-1,2,1,1),(0,1,2,-1,1),(0,1,2,1,-1)):
            with self.assertRaises(ValueError):
                predict(*args)
        with self.assertRaises(ValueError):
            correct(0,1,0,0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test:
        unittest.main(argv=["scalar_filter.py"],verbosity=2)
    else:
        rs=replay(fixture())
        for row in rs:
            print(*(str(row[k]) if row[k] is None or k in ("t","v") else f"{float(row[k]):.4f}"
                    for k in ("t","v","truth","observation","dead_reckoning","estimate","prior_variance","variance","k","innovation")))
        pts=[row for row in rs if row["observation"] is not None]
        print("same observed frames",[(k,rms(pts,k)) for k in ("estimate","observation","dead_reckoning")])
        print("all frames",[(k,rms(rs,k)) for k in ("estimate","dead_reckoning")])
