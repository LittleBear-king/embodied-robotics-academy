"""Synthetic, standard-library-only diagnostic: RMS does not identify failure type."""
from collections import Counter
from fractions import Fraction as Q
import argparse
import json
import math
from statistics import median
import unittest

LEVELS = tuple(Q(k, 2) for k in range(-3, 4))
TIMES = tuple(k for k in range(-3, 4) for _ in range(28))


def fixture():
    jitter = LEVELS * 2 + LEVELS[::-1] * 2
    impulse = [Q(0)] * len(TIMES)
    impulse[97] = Q(14)
    return {
        "jitter": list(jitter*7),
        "bias": [Q(1)]*len(TIMES),
        "drift": [Q(t,2) for t in TIMES],
        "outlier": impulse,
    }


def mean(x):
    return sum(x, Q(0))/len(x)


def moments(e):
    mu = mean(e)
    q = mean([v*v for v in e])
    med = median(e)
    return {"mean": mu, "mean_square": q, "population_variance": q-mu*mu,
            "median": med, "mad": median([abs(v-med) for v in e]),
            "max_abs": max(map(abs, e))}


def summarize(t, e):
    if len(t) != len(e) or not e:
        raise ValueError("observations and times must be paired and nonempty")
    mu_t, mu_e = mean(t), mean(e)
    denom = sum((a-mu_t)**2 for a in t)
    slope = sum((a-mu_t)*(b-mu_e) for a,b in zip(t,e))/denom if denom else None
    grouped = {}
    for a,b in zip(t,e):
        grouped.setdefault(a, []).append(b)
    return {"overall": moments(e), "slope_per_epoch": slope,
            "n":len(e), "groups":[{"epoch":a, "n":len(v), **moments(v)}
                                   for a,v in sorted(grouped.items())]}


class Check(unittest.TestCase):
    def test_exact_rms_equal(self):
        for e in fixture().values():
            self.assertEqual(moments(e)["mean_square"],1)

    def test_bias_jitter_split(self):
        f=fixture()
        self.assertEqual(moments(f["bias"])["mean"],1)
        self.assertEqual(moments(f["bias"])["population_variance"],0)
        self.assertEqual(moments(f["jitter"])["mean"],0)
        self.assertEqual(moments(f["jitter"])["population_variance"],1)

    def test_identical_histogram_not_identical_time(self):
        f=fixture()
        self.assertEqual(Counter(f["jitter"]),Counter(f["drift"]))
        a,b=[summarize(TIMES,f[k]) for k in ("jitter","drift")]
        self.assertEqual(a["overall"],b["overall"])
        self.assertEqual(a["slope_per_epoch"],0)
        self.assertEqual(b["slope_per_epoch"],Q(1,2))
        self.assertTrue(all(g["population_variance"]==1 for g in a["groups"]))
        self.assertTrue(all(g["population_variance"]==0 for g in b["groups"]))

    def test_sparse_outlier_and_mad_limit(self):
        r=summarize(TIMES,fixture()["outlier"])
        self.assertEqual(r["overall"]["mad"],0)
        self.assertEqual(r["overall"]["max_abs"],14)
        self.assertEqual(r["overall"]["mean"],Q(1,14))
        self.assertEqual(sum(g["max_abs"]>0 for g in r["groups"]),1)
        self.assertEqual(r["slope_per_epoch"],0)

    def test_aggregate_group_decomposition(self):
        for e in fixture().values():
            r=summarize(TIMES,e)
            m=r["overall"]["mean"]
            within=sum(g["n"]*g["population_variance"] for g in r["groups"])/r["n"]
            between=sum(g["n"]*(g["mean"]-m)**2 for g in r["groups"])/r["n"]
            self.assertEqual(within+between,r["overall"]["population_variance"])

    def test_zero_time_span_cannot_measure_slope(self):
        r=summarize((2,2),(Q(1),Q(-1)))
        self.assertIsNone(r["slope_per_epoch"])
        with self.assertRaises(ValueError):
            summarize((2,),())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    p.add_argument("--json",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["equal_rms.py"],verbosity=2)
    else:
        rs={k:summarize(TIMES,v) for k,v in fixture().items()}
        if a.json:
            print(json.dumps(rs, indent=2, default=str, sort_keys=True))
        else:
            for k,r in rs.items():
                g=r["overall"]
                print(k, "N", r["n"], "RMS", math.sqrt(g["mean_square"]),
                      "mean", g["mean"], "var", g["population_variance"],
                      "median/MAD", g["median"], g["mad"], "max", g["max_abs"],
                      "slope", r["slope_per_epoch"],
                      "group means", [str(v["mean"]) for v in r["groups"]])
