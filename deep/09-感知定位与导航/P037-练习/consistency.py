"""Independent synthetic scalar trials; NIS/NEES are not deployment thresholds."""
from math import sqrt
from random import Random
from statistics import fmean
import argparse
import unittest

P=2.
R_TRUE=3.
N=4096
SEED=37037


def score(prior, observation, claimed_r, truth=None):
    """Prediction and observation already refer to the same synthetic epoch."""
    if claimed_r<=0:
        raise ValueError("positive observation variance required")
    s=P+claimed_r
    k=P/s
    d=observation-prior
    after=prior+k*d
    pos_var=(1-k)**2*P+k*k*claimed_r
    return d*d/s,None if truth is None else (after-truth)**2/pos_var,after,pos_var


def trials(count=N,seed=SEED,claimed_r=R_TRUE,bias=0.,with_truth=True):
    rng=Random(seed)
    rows=[]
    for _ in range(count):
        # Keep draws identical across scenarios as a deliberate paired contrast.
        prior=rng.gauss(0,sqrt(P))+bias
        observed=rng.gauss(0,sqrt(R_TRUE))+bias
        rows.append(score(prior,observed,claimed_r,0. if with_truth else None))
    return rows


def summary(rows):
    truth_rows=[e for _,e,_,_ in rows if e is not None]
    return {
        "n_innovation":len(rows),
        "n_truth":len(truth_rows),
        "mean_nis":fmean(r[0] for r in rows),
        "mean_nees":fmean(truth_rows) if truth_rows else None,
        "assumed_post_var":rows[0][3],
    }


class Check(unittest.TestCase):
    def test_single_hand_score(self):
        nis,nees,after,p=score(2,3,3,0)
        self.assertAlmostEqual(nis,1/5)
        self.assertAlmostEqual(after,12/5)
        self.assertAlmostEqual(p,6/5)
        self.assertAlmostEqual(nees,24/5)

    def test_correct_fixed_seed(self):
        a=summary(trials())
        self.assertEqual(a["n_truth"],N)
        self.assertLess(abs(a["mean_nis"]-1),.12)
        self.assertLess(abs(a["mean_nees"]-1),.12)

    def test_overconfidence_theory(self):
        r=.3
        a=summary(trials(claimed_r=r))
        k=P/(P+r)
        true_var=(1-k)**2*P+k*k*R_TRUE
        self.assertAlmostEqual(a["mean_nis"],(P+R_TRUE)/(P+r),delta=.14)
        self.assertAlmostEqual(a["mean_nees"],true_var/a["assumed_post_var"],delta=.55)
        self.assertGreater(a["mean_nees"],6)

    def test_common_bias_preserves_nis_not_nees(self):
        a,b=map(summary,(trials(),trials(bias=2.)))
        self.assertAlmostEqual(a["mean_nis"],b["mean_nis"],places=13)
        self.assertGreater(b["mean_nees"],4)

    def test_missing_truth_is_not_zero(self):
        a,b=map(summary,(trials(),trials(with_truth=False)))
        self.assertEqual(a["mean_nis"],b["mean_nis"])
        self.assertEqual(b["n_truth"],0)
        self.assertIsNone(b["mean_nees"])

    def test_independent_trials_and_pairing(self):
        self.assertEqual(trials(count=7),trials(count=7))
        self.assertNotEqual(trials(count=7),trials(count=7,seed=SEED+1))
        with self.assertRaises(ValueError):
            score(2,3,0,0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["consistency.py"],verbosity=2)
    else:
        for name,opts in (("matched",{}),("optimistic R",{"claimed_r":.3}),
                          ("common bias",{"bias":2.}),("offline truth unavailable",{"with_truth":False})):
            print(name,summary(trials(**opts)))
