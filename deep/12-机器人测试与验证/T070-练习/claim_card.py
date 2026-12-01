"""Fixed synthetic card; no actual lifetime or authentication of independence."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from math import expm1, log
import sys
import unittest

@dataclass(frozen=True)
class Unit:
    entity: str
    profile: str
    duration: int
    state: str

P="toy/route/v1"
HORIZON=8
CLEAN=tuple(Unit(f"sim-{k:02d}",P,8,"complete") for k in range(10))
SHORT=(Unit("sim-short-1",P,5,"censored"),Unit("sim-short-2",P,7,"censored"))

def ledger(rows,profile,horizon):
    seen=set()
    counts={k:0 for k in ("complete","event","censored","out_of_scope","unknown")}
    if not profile or horizon<=0 or not rows:
        raise ValueError("need explicit profile, horizon and observations")
    for r in rows:
        if not r.entity or r.entity in seen:
            raise ValueError("independent entity keys not unique")
        seen.add(r.entity)
        if r.duration<0 or r.state not in {"complete","event","censored","unknown"}:
            raise ValueError("invalid observation")
        if r.profile!=profile:
            counts["out_of_scope"]+=1
        elif r.state=="event":
            if not 0<=r.duration<=horizon: raise ValueError("event not in horizon")
            counts["event"]+=1
        elif r.state=="complete":
            if r.duration!=horizon: raise ValueError("completion not at fixed horizon")
            counts["complete"]+=1
        elif r.state=="censored":
            if not 0<=r.duration<horizon: raise ValueError("censor must precede endpoint")
            counts["censored"]+=1
        else:
            counts["unknown"]+=1
    return counts

def zero_failure_upper(n,alpha):
    if type(n)!=int or n<=0 or not 0<alpha<1:
        raise ValueError("positive n and 0<alpha<1 required")
    return -expm1(log(alpha)/n)

def fixed_card(rows,profile,horizon,declared_iid=False,alpha=0.05):
    counts=ledger(rows,profile,horizon)
    if not declared_iid or counts["complete"]!=len(rows):
        return counts,None
    return counts,zero_failure_upper(counts["complete"],alpha)

class Checks(unittest.TestCase):
    def test_clean_exact_tail_inverse(self):
        counts,upper=fixed_card(CLEAN,P,HORIZON,True)
        self.assertEqual(counts["complete"],10)
        self.assertAlmostEqual((1-upper)**10,0.05,places=14)
        self.assertAlmostEqual(upper,0.2588655509,places=9)
    def test_no_promotion_from_censored_or_mixed(self):
        for extra,field in ((SHORT,"censored"),
                            ((Unit("x","toy/other/v1",8,"complete"),),"out_of_scope"),
                            ((Unit("x",P,8,"unknown"),),"unknown"),
                            ((Unit("x",P,4,"event"),),"event")):
            with self.subTest(field=field):
                counts,upper=fixed_card(CLEAN+extra,P,HORIZON,True)
                self.assertIsNone(upper)
                self.assertEqual(counts[field],len(extra))
    def test_independence_not_from_unique_keys(self):
        self.assertIsNone(fixed_card(CLEAN,P,HORIZON)[1])
        with self.assertRaises(ValueError): fixed_card(CLEAN+(CLEAN[0],),P,HORIZON,True)
    def test_exact_target_inequality(self):
        target=Q(1,10)
        self.assertGreater((1-target)**28,Q(1,20))
        self.assertLessEqual((1-target)**29,Q(1,20))
        self.assertLessEqual(zero_failure_upper(29,.05),.10)
        self.assertGreater(zero_failure_upper(28,.05),.10)
    def test_bad_endpoint_and_bad_alpha(self):
        with self.assertRaises(ValueError):
            fixed_card((replace(CLEAN[0],duration=7),),P,HORIZON,True)
        with self.assertRaises(ValueError):
            fixed_card(CLEAN,P,HORIZON,True,1)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for r in (CLEAN,CLEAN+SHORT):
            counts,upper=fixed_card(r,P,HORIZON,True)
            print(P,HORIZON,counts,"conditional synthetic upper:",
                  "not issued" if upper is None else f"{upper:.9f}")
        print("No device rating, no production or operational approval.")
    else: sys.exit("use --test or no argument")
