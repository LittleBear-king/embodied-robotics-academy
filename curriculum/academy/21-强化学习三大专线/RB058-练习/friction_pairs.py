"""Paper joint support and paired evidence. No sampling, assets, sim or device I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION="paper-friction-pairs-v1"
ORDER=("left_front","left_rear","right_front","right_rear")
ROLES=("L","R")
LOW,HIGH=Q(2,5),Q(2)
SAME=((LOW,)*4,(HIGH,)*4)
SPLIT=((LOW,LOW,HIGH,HIGH),(HIGH,HIGH,LOW,LOW))

def check_coeffs(row):
    if type(row) is not tuple or len(row)!=4 or any(type(x) is not Q or x<0 for x in row):
        raise ValueError("coefficient-row")

def cover(rows):
    for row in rows:
        check_coeffs(row)
    if not rows:
        raise ValueError("plan")
    marginals=tuple(tuple(sorted(column)) for column in zip(*rows))
    delta=tuple((a+b-c-d)/2 for a,b,c,d in rows)
    return dict(marginals=marginals,delta=delta,unequal_sides=sum(x!=0 for x in delta),
                planned=len(rows))

@dataclass(frozen=True)
class Side:
    run: str
    state: str
    role: str
    slip_mm_s: int | None
    frame: str="paper-forward"
    version: str=VERSION

def slip_pair(run,obs):
    data={}
    for s in obs:
        if (s.run,s.frame,s.version)!=(run,"paper-forward",VERSION):
            raise ValueError("identity")
        if s.role not in ROLES or s.role in data:
            raise ValueError("role")
        if s.state not in ("contact","no_contact","missing"):
            raise ValueError("state")
        if s.state=="contact" and type(s.slip_mm_s) is not int:
            raise ValueError("contact-without-witness")
        if s.state!="contact" and s.slip_mm_s is not None:
            raise ValueError("unapplicable")
        data[s.role]=(s.state,s.slip_mm_s)
    sides={key:data.get(key,("missing",None)) for key in ROLES}
    l,r=(sides[k][1] for k in ROLES)
    contrast=l-r if l is not None and r is not None else None
    return dict(sides=sides,left_minus_right_mm_s=contrast)

SLIP_A=(Side("P-L","contact","L",8),Side("P-L","contact","R",2))
SLIP_B=(Side("P-R","contact","L",1),Side("P-R","no_contact","R",None))

def serial_cover(rows):
    d=cover(rows)
    return dict(marginals=[[str(x) for x in col] for col in d["marginals"]],
                delta=[str(x) for x in d["delta"]],
                unequal_sides=d["unequal_sides"],planned=d["planned"])

def report():
    return dict(contract=VERSION,columns=ORDER,cfg_shared=serial_cover(SAME),
                cfg_split=serial_cover(SPLIT),paper_slip_left_low=slip_pair("P-L",SLIP_A),
                paper_slip_right_low=slip_pair("P-R",SLIP_B))

class Verify(unittest.TestCase):
    def test_fixed_counterexample(self):
        a,b=cover(SAME),cover(SPLIT)
        self.assertEqual(a["marginals"],b["marginals"])
        self.assertEqual((a["delta"],b["delta"]),((0,0),(Q(-8,5),Q(8,5))))
        self.assertEqual((a["unequal_sides"],b["unequal_sides"]),(0,2))

    def test_exhaustive_two_row_contrast(self):
        possible=list(product((LOW,HIGH),repeat=4))
        cases=0
        for rows in product(possible,repeat=2):
            d=cover(rows)
            ref=tuple((r[:2].count(HIGH)-r[2:].count(HIGH))*Q(4,5) for r in rows)
            self.assertEqual(d["delta"],ref)
            self.assertEqual(d["unequal_sides"],sum(x!=0 for x in ref))
            self.assertEqual(cover(tuple(r[2:]+r[:2] for r in rows))["delta"],
                             tuple(-x for x in ref))
            cases+=1
        self.assertEqual(cases,256)

    def test_contact_not_zero(self):
        a,b=slip_pair("P-L",SLIP_A),slip_pair("P-R",SLIP_B)
        self.assertEqual(a["left_minus_right_mm_s"],6)
        self.assertIsNone(b["left_minus_right_mm_s"])
        self.assertEqual(b["sides"]["R"],("no_contact",None))
        missing=slip_pair("P-R",SLIP_B[:1])
        self.assertEqual(missing["sides"]["R"],("missing",None))

    def test_measured_zero_is_valid(self):
        a=slip_pair("Q",(Side("Q","contact","L",0),Side("Q","contact","R",0)))
        self.assertEqual(a["left_minus_right_mm_s"],0)

    def test_adversarial_bad_receipts(self):
        for bad in (replace(SLIP_A[0],run="wrong"),replace(SLIP_A[0],frame="raw"),
                    replace(SLIP_A[0],state="missing"),replace(SLIP_A[0],slip_mm_s=True),
                    replace(SLIP_A[0],slip_mm_s=None),replace(SLIP_A[0],version="wrong")):
            with self.assertRaises(ValueError):
                slip_pair("P-L",(bad,)+SLIP_A[1:])
        with self.assertRaises(ValueError):
            slip_pair("P-L",SLIP_A+SLIP_A[:1])

    def test_coverage_not_physics(self):
        with self.assertRaises(ValueError):
            cover(((LOW,HIGH,LOW),))
        with self.assertRaises(ValueError):
            cover(())
        with self.assertRaises(ValueError):
            cover(((LOW,HIGH,LOW,Q(-1)),))
        self.assertEqual(slip_pair("P-L",SLIP_A[::-1]),slip_pair("P-L",SLIP_A))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
