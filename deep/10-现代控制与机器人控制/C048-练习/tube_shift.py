"""Exact arithmetic tube MPC feasibility witnesses; never commands a device."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import sys
import unittest

R=F(1,5)
Z=F(4,5)
V=F(1,10)
X=F(1)
U=F(1,5)
ZF=F(1,5)
W=F(1,10)


@dataclass(frozen=True)
class Plan:
    start: F
    moves: tuple[F,...]

    def centers(self):
        points=[self.start]
        for val in self.moves:
            points.append(points[-1]+val)
        return points

    def feasible(self):
        states=self.centers()
        return bool(self.moves) and all(abs(p)<=Z for p in states) and all(
            abs(v)<=V for v in self.moves) and abs(states[-1])<=ZF


def planned(center,horizon=3):
    excess=max(F(0),abs(center)-ZF)
    if horizon<1 or abs(center)>Z or excess>horizon*V:
        return None
    movement=-(1 if center>=0 else -1)*excess/horizon
    candidate=Plan(center,(movement,)*horizon)
    return candidate if candidate.feasible() else None


def with_flexible_center(actual,horizon=3):
    bound=min(Z,ZF+horizon*V)
    left=max(-bound,actual-R)
    right=min(bound,actual+R)
    return None if left>right else planned(min(max(F(0),left),right),horizon)


def shift(approved):
    if not approved.feasible():
        raise ValueError("not an approved nominal plan")
    centers=approved.centers()
    return Plan(centers[1],approved.moves[1:]+(-centers[-1]/2,))


def accept(actual,maybe_plan):
    if maybe_plan is None or not maybe_plan.feasible():
        return "NO_NOMINAL_CERTIFICATE",None
    if abs(actual-maybe_plan.start)>R or abs(actual)>X:
        return "INITIAL_CONTAINMENT_INVALID",None
    return "SIMULATE",maybe_plan.moves[0]-(actual-maybe_plan.start)/2


class Evidence(unittest.TestCase):
    def test_terminal_independent_vertices(self):
        for x in (-ZF,F(0),ZF):
            v=-x/2
            self.assertLessEqual(abs(v),V)
            self.assertLessEqual(abs(x+v),ZF)
        self.assertIsNone(planned(F(51,100)))
        self.assertTrue(planned(F(1,2)).feasible())

    def test_shift_recursive_for_all_discrete_extreme_sequences(self):
        for word in product((-W,W),repeat=3):
            z0=F(1,2)
            x=z0+R
            plan=planned(z0)
            for w in word:
                status,u=accept(x,plan)
                self.assertEqual(status,"SIMULATE")
                self.assertLessEqual(abs(u),U)
                error=x-plan.start
                x+=u+w
                plan=shift(plan)
                self.assertEqual(x-plan.start,error/2+w)
                self.assertTrue(plan.feasible())
                self.assertLessEqual(abs(x),X)
                self.assertLessEqual(abs(x-plan.start),R)

    def test_flexible_center_vs_illegally_reset_nominal(self):
        x=F(7,10)
        candidate=with_flexible_center(x)
        self.assertEqual(candidate.start,F(1,2))
        self.assertIsNone(planned(x))
        self.assertEqual(accept(x,candidate),("SIMULATE",F(-1,5)))
        self.assertEqual(accept(F(71,100),with_flexible_center(F(71,100))),
                         ("NO_NOMINAL_CERTIFICATE",None))
        self.assertEqual(accept(x,planned(F(49,100))),
                         ("INITIAL_CONTAINMENT_INVALID",None))

    def test_terminal_input_is_required_for_shift(self):
        # Same limit on states but invalid terminal candidate must not enter shift.
        p=Plan(F(3,5),(F(-1,10),)*3)
        self.assertTrue(all(abs(s)<=Z for s in p.centers()))
        self.assertGreater(abs(p.centers()[-1]),ZF)
        with self.assertRaises(ValueError):
            shift(p)

    def test_wrong_terminal_bound_has_explicit_witness(self):
        # Claims z=.3 is terminal under the chosen law would require v=-.15.
        self.assertGreater(abs(-F(3,10)/2),V)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        x=F(7,10)
        p=with_flexible_center(x)
        for w in (W,-W,W):
            _,u=accept(x,p)
            print("x",x,"z",p.start,"e",x-p.start,"u",u,"w",w,"plan",p.moves)
            x+=u+w
            p=shift(p)
        print("terminal law, shifted horizon =",p)
        print(accept(F(71,100),with_flexible_center(F(71,100))))
    else:
        unittest.main()
