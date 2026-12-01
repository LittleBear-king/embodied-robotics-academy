"""Exact synthetic scenario strata; no physical scales, devices or actuators."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
from itertools import combinations,product
import sys
import unittest

KEYS=tuple(product(("shadow","mid","bright"),("firm","soft"),("clear","moving")))

def ambient(x):
    if not isinstance(x,Q): return None
    if not 0<=x<=1: return None
    return "shadow" if x<Q(1,3) else "mid" if x<Q(2,3) else "bright"

@dataclass(frozen=True)
class Observation:
    trial: str
    light: Q
    surface: str
    traffic: str
    outcome: str

def reconcile(rows):
    if len({row.trial for row in rows})!=len(rows) or any(not r.trial for r in rows):
        raise ValueError("unique exact observation identity required")
    staged={}
    unknown=[]
    for r in rows:
        k=(ambient(r.light),r.surface,r.traffic)
        if k not in KEYS or r.outcome not in ("pass","fail"):
            unknown.append(r.trial)
        else:
            staged.setdefault(k,[]).append(r.outcome)
    return staged,tuple(unknown)

def pair_covered(keys):
    if any(k not in KEYS for k in keys): raise ValueError("unknown stratum")
    return {(i,j,k[i],k[j]) for k in keys for i,j in combinations(range(3),2)}

ROWS=tuple(Observation(str(i),{"shadow":Q(0),"mid":Q(1,3),"bright":Q(2,3)}[l],
                       s,t,"pass") for i,(l,s,t) in enumerate(KEYS)
           if (l,s,t)!=("shadow","soft","moving"))

class Tests(unittest.TestCase):
    def test_exact_edges_and_excluded_range(self):
        for x,y in ((Q(0),"shadow"),(Q(1,3),"mid"),(Q(2,3),"bright"),(Q(1),"bright"),
                    (Q(-1,9),None),(Q(2),None),(0.5,None)):
            self.assertEqual(ambient(x),y)
    def test_pair_appearance_hides_missing_triple(self):
        seen,_=reconcile(ROWS)
        self.assertEqual(len(KEYS),12)
        self.assertEqual(len(seen),11)
        self.assertEqual(set(KEYS)-seen.keys(),{("shadow","soft","moving")})
        self.assertEqual(len(pair_covered(seen)),16)
        self.assertEqual(pair_covered(seen),pair_covered(KEYS))
    def test_known_failure_is_an_observation_not_success(self):
        r=replace(ROWS[0],trial="independent debatable",outcome="fail")
        have,_=reconcile(ROWS+(r,))
        self.assertEqual(len(have),11)
        self.assertIn(["pass","fail"],have.values())
    def test_missing_not_new_cell(self):
        r=replace(ROWS[0],trial="runner/suspended",outcome="pending")
        unknown=replace(ROWS[0],trial="out",light=Q(2))
        have,missing=reconcile(ROWS+(r,unknown))
        self.assertEqual(len(have),11)
        self.assertEqual(missing,("runner/suspended","out"))
    def test_duplicate_identity_not_new_case(self):
        with self.assertRaises(ValueError): reconcile(ROWS+(ROWS[0],))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        known,unknown=reconcile(ROWS)
        print(len(known),len(KEYS),"strata; pairs",len(pair_covered(known)),
              len(pair_covered(KEYS)),"missing",sorted(set(KEYS)-known.keys()))
        print("Synthetic normalization only; no lux, floor or passage claim.")
    else: sys.exit("use --test or no argument")
