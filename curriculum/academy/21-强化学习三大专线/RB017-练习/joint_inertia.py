from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Row:
    alpha: int
    torque: int
    version: str = "inertia-paper-v1"
    epoch: int = 1
    axis: str = "paper-joint"
    pose: str = "locked-pose"
    au: str = "rad/s^2"
    tu: str = "mN*m"
    role: str = "net-torque-plus-constant"

def estimate(rows):
    data = {}
    for r in rows:
        if (r.version != "inertia-paper-v1" or type(r.epoch) is not int or r.epoch != 1
                or r.axis != "paper-joint" or r.pose != "locked-pose"
                or r.au != "rad/s^2" or r.tu != "mN*m"
                or r.role != "net-torque-plus-constant"
                or type(r.alpha) is not int or type(r.torque) is not int):
            return "INVALID", None, None
        if r.alpha in data and data[r.alpha] != r.torque:
            return "CONFLICT", None, None
        data[r.alpha] = r.torque
    if len(data) < 2:
        return "UNIDENTIFIED", None, None
    lo, hi = min(data), max(data)
    j = F(data[hi]-data[lo], hi-lo)
    b = data[lo]-j*lo
    if any(j*a+b != t for a,t in data.items()):
        return "MODEL_MISMATCH", None, None
    if j <= 0:
        return "NONPOSITIVE", None, None
    return "EXACT_IN_MODEL", j, b

def mass_projection(m11, m12, m22):
    if m11<=0 or m22<=0 or m11*m22-m12*m12<=0:
        raise ValueError("positive definite required")
    return F(m11), F(m11)-F(m12*m12,m22)

class Checks(unittest.TestCase):
    def test_identification(self):
        self.assertEqual(estimate((Row(-2,-1),Row(0,3),Row(2,7))),
                         ("EXACT_IN_MODEL",2,3))
        self.assertEqual(estimate((Row(2,7),Row(2,7)))[0],"UNIDENTIFIED")

    def test_rational_and_permutation(self):
        rows=(Row(-2,-2),Row(0,1),Row(2,4))
        self.assertEqual(estimate(rows[::-1]),("EXACT_IN_MODEL",F(3,2),1))
        self.assertEqual(estimate(rows+(rows[0],)),estimate(rows))

    def test_negative(self):
        self.assertEqual(estimate((Row(-2,-1),Row(0,4),Row(2,7)))[0],"MODEL_MISMATCH")
        self.assertEqual(estimate((Row(-2,7),Row(2,-1)))[0],"NONPOSITIVE")
        self.assertEqual(estimate((Row(2,7),Row(2,8)))[0],"CONFLICT")
        self.assertEqual(estimate(())[0],"UNIDENTIFIED")

    def test_identity(self):
        for kw in (dict(tu="N*m"),dict(au="deg/s^2"),dict(role="command-echo"),
                   dict(axis="other"),dict(pose="free"),dict(epoch=0),
                   dict(version="old"),dict(alpha=True)):
            self.assertEqual(estimate((Row(-2,-1),replace(Row(2,7),**kw)))[0],"INVALID")

    def test_boundary_condition(self):
        self.assertEqual(mass_projection(6,2,4),(6,5))
        self.assertEqual(mass_projection(6,0,4),(6,6))
        with self.assertRaises(ValueError):
            mass_projection(6,6,4)

    def test_grid(self):
        count=0
        for j,b,a,d in product(range(1,7),range(-3,4),range(-4,4),range(1,5)):
            rows=(Row(a,j*a+b),Row(a+d,j*(a+d)+b),Row(a+2*d,j*(a+2*d)+b))
            self.assertEqual(estimate(rows),("EXACT_IN_MODEL",j,b))
            mutated=(rows[0],replace(rows[1],torque=rows[1].torque+1),rows[2])
            self.assertEqual(estimate(mutated)[0],"MODEL_MISMATCH")
            count+=1
        self.assertEqual(count,1344)

def report():
    print("inertia-paper-v1; rad/s^2; mN*m; 1 slope unit=0.001 kg*m^2; physical=UNVERIFIED")
    for name, rows in (
        ("paired-and-zero",(Row(-2,-1),Row(0,3),Row(2,7))),
        ("single-point",(Row(2,7),)),
        ("inconsistent-center",(Row(-2,-1),Row(0,4),Row(2,7))),
        ("wrong-source",(Row(-2,-1),replace(Row(2,7),role="command-echo"))),
        ("negative-slope",(Row(-2,7),Row(2,-1))),
    ):
        tag,j,b=estimate(rows)
        print(name,tuple((r.alpha,r.torque) for r in rows),tag,j,b)
    print("closed-other/free-other",*mass_projection(6,2,4))
    print("grid=1344 effect-lines + 1344 incompatible-center negatives")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
