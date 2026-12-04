"""Synthetic weighted initial-state table; no RNG/system/engine calls."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class State:
    pitch_deg: int
    side_deg: int
    rate_deg_s: int = 0


SS = tuple(State(p,s) for p,s in product((-20,20),(-4,4)))
SAME = ((SS[0],1),(SS[3],1))
OPPOSITE = ((SS[1],1),(SS[2],1))
CARTESIAN = tuple((s,1) for s in SS)


def gate(s):
    if any(type(v) is not int for v in vars(s).values()):
        return "invalid_value"
    if abs(s.pitch_deg)>20 or abs(s.side_deg)>4:
        return "outside_axis"
    if abs(s.rate_deg_s)>2:
        return "outside_rate"
    if abs(s.pitch_deg+5*s.side_deg)>20:
        return "outside_coupled"
    return "adopted"


def audit(table):
    if not table or any(type(w) is not int or w<=0 for _,w in table):
        raise ValueError("expected nonempty table of positive integer weights")
    count = Counter()
    proposed = Counter()
    adopted = Counter()
    for s,w in table:
        code = gate(s)
        count[code] += w
        if code != "invalid_value":
            proposed[(s.pitch_deg,s.side_deg)] += w
        if code == "adopted":
            adopted[(s.pitch_deg,s.side_deg)] += w
    total = sum(count.values())
    n = count["adopted"]
    return {"total": total, "counts": dict(count),
            "proposed_joint_mass": [[*k,str(Q(w,total))] for k,w in sorted(proposed.items())],
            "adopted_joint_mass": ([[*k,str(Q(w,n))] for k,w in sorted(adopted.items())]
                                   if n else None), "accepted_mass": str(Q(n,total))}


def marginals(table):
    total = sum(w for _,w in table)
    out = []
    for field in ("pitch_deg","side_deg"):
        m = Counter()
        for s,w in table:
            m[getattr(s,field)] += w
        out.append({k:str(Q(w,total)) for k,w in sorted(m.items())})
    return out


def report():
    return {"version":"paper-pose-v1","units":["deg","deg","deg/s"],"weight_unit":"ticket",
            "same":audit(SAME),"opposite":audit(OPPOSITE),"cartesian":audit(CARTESIAN),
            "same_marginals":marginals(SAME),"opposite_marginals":marginals(OPPOSITE),
            "same_angles_high_rate":audit(((State(20,-4,3),1),))}


class Checks(unittest.TestCase):
    def test_same_marginals_different_joint(self):
        self.assertEqual(marginals(SAME),marginals(OPPOSITE))
        self.assertEqual(audit(SAME)["accepted_mass"],"0")
        self.assertIsNone(audit(SAME)["adopted_joint_mass"])
        self.assertEqual(audit(OPPOSITE)["accepted_mass"],"1")

    def test_cartesian_conditioning(self):
        self.assertEqual(audit(CARTESIAN)["accepted_mass"],"1/2")
        self.assertEqual(audit(CARTESIAN)["adopted_joint_mass"],[[-20,4,"1/2"],[20,-4,"1/2"]])
        for table in permutations(CARTESIAN):
            self.assertEqual(audit(table),audit(CARTESIAN))

    def test_rates_and_exact_boundaries(self):
        self.assertEqual(gate(State(20,0,2)),"adopted")
        self.assertEqual(gate(State(20,1,2)),"outside_coupled")
        self.assertEqual(gate(State(20,-4,3)),"outside_rate")
        self.assertEqual(gate(State(21,-4,0)),"outside_axis")
        self.assertEqual(gate(State(0,0,0)),"adopted")

    def test_bad_inputs(self):
        self.assertEqual(gate(State(True,0,0)),"invalid_value")
        self.assertEqual(gate(State(0,None,0)),"invalid_value")
        for bad in ((),((SS[0],0),),((SS[0],True),),((SS[0],-1),)):
            with self.assertRaises(ValueError):
                audit(bad)

    def test_no_renormalization_of_failed_tickets(self):
        r = audit(((SS[1],3),(SS[0],2),(State(None,0),1)))
        self.assertEqual(r["total"],6)
        self.assertEqual(r["counts"],{"adopted":3,"outside_coupled":2,"invalid_value":1})
        self.assertEqual(r["accepted_mass"],"1/2")
        self.assertEqual(r["adopted_joint_mass"],[[-20,4,"1"]])

    def test_independent_interval_grid(self):
        for s in range(-5,6):
            valid_pitch = set(range(max(-20,-20-5*s),min(20,20-5*s)+1))
            for p,r in product(range(-21,22),range(-3,4)):
                want = abs(s)<=4 and p in valid_pitch and r in (-2,-1,0,1,2)
                self.assertEqual(gate(State(p,s,r))=="adopted",want)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
