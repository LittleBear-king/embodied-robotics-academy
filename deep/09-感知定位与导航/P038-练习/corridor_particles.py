"""Exact synthetic corridor particle fixture, no real robot, no dependencies."""
from collections import Counter
from fractions import Fraction as F
import argparse
import unittest

START = tuple((c,i,F(1,12)) for c in ("east","west") for i in range(6))


def normal(rows):
    rows=tuple((c,x,F(w)) for c,x,w in rows)
    if not rows or any(w<0 for c,x,w in rows):
        raise ValueError("missing or negative mass")
    s=sum(w for c,x,w in rows)
    if not s:
        raise ValueError("zero evidence under this particle model")
    return tuple((c,x,w/s) for c,x,w in rows)


def motion(rows, displacement=1):
    return tuple((c,x+displacement,w) for c,x,w in rows)


def observation(rows, kind):
    if kind is None:
        return normal(rows)

    def likelihood(c,x):
        if kind=="same":
            return F(4,5) if x==3 else F(1,25)
        if kind in ("landmark-east","landmark-west"):
            return F(19,20) if c==kind.split("-")[1] else F(1,20)
        raise ValueError("unknown observation")
    return normal((c,x,w*likelihood(c,x)) for c,x,w in rows)


def masses(rows):
    out=dict(east=F(0),west=F(0))
    for c,x,w in normal(rows):
        out[c]+=w
    return out


def ess(rows):
    return 1/sum(w*w for c,x,w in normal(rows))


def resample(rows, phase):
    rows=normal(rows)
    n=len(rows)
    phase=F(phase)
    if not 0<=phase<F(1,n):
        raise ValueError("phase out of one lattice interval")
    ans=[]
    j,cumulative=0,rows[0][2]
    for i in range(n):
        point=phase+F(i,n)
        while point>=cumulative:
            j+=1
            cumulative+=rows[j][2]
        c,x,_=rows[j]
        ans.append((c,x,F(1,n)))
    return tuple(ans)


def weak_fixture():
    return tuple((c,x,F(4,25) if c=="east" else F(1,150)) for c,x,_ in START)


class Check(unittest.TestCase):
    def test_same_landmark_does_not_break_symmetry(self):
        rows=observation(motion(START),"same")
        self.assertEqual(masses(rows),{"east":F(1,2),"west":F(1,2)})
        self.assertEqual(ess(rows),F(250,81))
        self.assertTrue(all(sum(w for c,x,w in rows if c==group and x==3)==F(2,5)
                            for group in ("east","west")))

    def test_identity_landmark_breaks_symmetry_after_resample(self):
        a=resample(observation(motion(START),"same"),F(1,24))
        self.assertEqual(masses(a),{"east":F(1,2),"west":F(1,2)})
        self.assertEqual(ess(a),12)
        b=observation(a,"landmark-east")
        self.assertEqual(masses(b),{"east":F(19,20),"west":F(1,20)})

    def test_weak_mode_can_die_or_survive_same_weights(self):
        a=weak_fixture()
        self.assertEqual(masses(a)["west"],F(1,25))
        self.assertGreater(ess(a),6)
        lost=resample(a,F(1,48))
        kept=resample(a,F(1,16))
        self.assertEqual(masses(lost)["west"],0)
        self.assertEqual(masses(kept)["west"],F(1,12))
        self.assertEqual(ess(lost),ess(kept))
        self.assertEqual(masses(observation(lost,"landmark-west"))["west"],0)

    def test_phase_ensemble_matches_expected_count(self):
        a=weak_fixture()
        n=len(a)
        k=100
        counts=[Counter(c for c,_,_ in resample(a,F(2*i+1,2*k*n)))["west"] for i in range(k)]
        self.assertEqual(sum(counts),48)
        self.assertEqual(sum(c==0 for c in counts),52)

    def test_missing_and_no_crossing(self):
        a=motion(START,3)
        self.assertEqual(observation(a,None),a)
        self.assertEqual([c for c,_,_ in a],[c for c,_,_ in START])
        self.assertEqual([x for _,x,_ in a],[x+3 for _,x,_ in START])

    def test_invalid_zero_mass_and_phase(self):
        with self.assertRaisesRegex(ValueError,"zero evidence"):
            normal((("east",0,0),))
        with self.assertRaises(ValueError):
            resample(START,F(1,12))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["corridor_particles.py"],verbosity=2)
    else:
        same=observation(motion(START),"same")
        res=resample(same,F(1,24))
        for label,rows in (("start",START),("same observation",same),
                           ("balanced resample",res),("independent landmark",observation(res,"landmark-east")),
                           ("weak before",weak_fixture()),("weak lost",resample(weak_fixture(),F(1,48))),
                           ("weak kept",resample(weak_fixture(),F(1,16)))):
            print(label,{c:str(w) for c,w in masses(rows).items()},"ESS",str(ess(rows)),
                  "unique support",len({(c,x) for c,x,w in rows if w>0}))
