"""Exact offline paper noise injection. No devices, RNG, simulation, or inputs."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def rows(amplitude, coupling):
    a=F(amplitude)
    if a<0 or coupling not in ("independent","shared","opposite"):
        raise ValueError("unsupported paper noise family")
    axes=product((-1,1),repeat=2) if coupling=="independent" else (
        (s,s if coupling=="shared" else -s) for s in (-1,1))
    initial=list(axes)
    return [(a*l,a*r,F(1,len(initial))) for l,r in initial]


def compare(gap, noise, cutoff=0):
    if not noise or any(w<=0 for _,_,w in noise) or sum(w for _,_,w in noise)!=1:
        raise ValueError("invalid finite probability table")
    ml=sum(l*w for l,_,w in noise)
    mr=sum(r*w for _,r,w in noise)
    vl=sum((l-ml)**2*w for l,_,w in noise)
    vr=sum((r-mr)**2*w for _,r,w in noise)
    cov=sum((l-ml)*(r-mr)*w for l,r,w in noise)
    dist=defaultdict(F)
    for l,r,w in noise:
        dist[gap+l-r]+=w
    mean=sum(x*p for x,p in dist.items())
    return {"gap_mass":dict(sorted(dist.items())),"mean":mean,
            "gap_var":sum((x-mean)**2*w for x,w in dist.items()),
            "axis_variances":[vl,vr],"axis_covariance":cov,
            "trigger":sum((w for x,w in dist.items() if x<=cutoff),F(0)),
            "truth_trigger":gap<=cutoff}


def trace(initial, command, process, observe):
    if len(command)!=len(process) or len(process)!=len(observe):
        raise ValueError("mismatched time grid")
    state=initial
    ans=[]
    for u,p,e in zip(command,process,observe):
        state+=u+p
        ans.append((state,None if e is None else state+e))
    return ans


KINDS=("shared","independent","opposite")


def report():
    pairs={}
    for k in KINDS:
        p=compare(2,rows(2,k))
        p["gap_mass"]=list(p["gap_mass"].items())
        pairs[k]=p
    return json.dumps({"contract":"paper-noise-injection-v1","unit":"mm",
                       "pair":pairs,"observation":trace(10,(0,0),(0,0),(2,0)),
                       "process":trace(10,(0,0),(2,0),(0,0))},default=str,sort_keys=True)


class Tests(unittest.TestCase):
    def test_exact_outcomes(self):
        x=[compare(2,rows(2,k)) for k in KINDS]
        self.assertEqual([q["trigger"] for q in x],[0,F(1,4),F(1,2)])
        self.assertEqual([q["gap_var"] for q in x],[0,8,16])
        self.assertEqual([q["axis_covariance"] for q in x],[4,0,-4])
        self.assertEqual([q["axis_variances"] for q in x],[[4,4]]*3)

    def test_injection(self):
        o=trace(10,(0,0,0),(0,0,0),(2,0,0))
        p=trace(10,(0,0,0),(2,0,0),(0,0,0))
        self.assertEqual((o[0][1],p[0][1]),(12,12))
        self.assertEqual((o,p),([(10,12),(10,10),(10,10)],[(12,12)]*3))

    def test_missing(self):
        self.assertEqual(trace(10,(0,0),(2,0),(None,0)),[(12,None),(12,12)])
        self.assertEqual(trace(10,(0,0),(0,0),(0,None)),[(10,10),(10,None)])

    def test_invalid(self):
        for a,k in ((-1,"shared"),(1,"undefined")):
            with self.assertRaises(ValueError):
                rows(a,k)
        for n in ([],[(1,0,F(1,3))],[(1,0,-1),(0,0,2)]):
            with self.assertRaises(ValueError):
                compare(2,n)
        with self.assertRaises(ValueError):
            trace(0,(1,),(0,0),(0,))

    def test_covariance_and_trigger_oracle(self):
        for a,d,c,k in product(range(5),range(-4,5),range(-3,4),KINDS):
            p=compare(d,rows(a,k),c)
            self.assertEqual(p["gap_var"],sum(p["axis_variances"])-2*p["axis_covariance"])
            terms=([d] if k=="shared" else [d-2*a,d+2*a] if k=="opposite"
                   else [d-2*a,d,d,d+2*a])
            self.assertEqual(p["trigger"],F(sum(x<=c for x in terms),len(terms)))

    def test_boundary_and_label(self):
        x=compare(4,rows(2,"opposite"))
        self.assertEqual((x["trigger"],x["truth_trigger"]),(F(1,2),False))
        self.assertEqual(compare(0,rows(0,"shared"))["trigger"],1)
        self.assertEqual(json.loads(report())["pair"]["shared"]["gap_mass"],[["2","1"]])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(report())
    else:
        unittest.main()
