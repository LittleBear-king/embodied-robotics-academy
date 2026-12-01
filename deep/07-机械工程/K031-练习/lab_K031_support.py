"""Synthetic planar statics, not a joint or bearing safety/rating model."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest


def exact(x):
    if type(x) is int or isinstance(x,F):
        return F(x)
    raise ValueError("use exact int or Fraction for teaching inputs")


@dataclass(frozen=True)
class Case:
    a: F
    b: F
    x: F
    load: F           # positive means downward force
    couple: F         # CCW positive, sideways bending plane


def reactions(c):
    a,b,x,p,m=map(exact,(c.a,c.b,c.x,c.load,c.couple))
    if not a < b:
        raise ValueError("distinct ordered support centers required")
    rb=(p*(x-a)-m)/(b-a)
    ra=p-rb
    return ra,rb


def balance(c, values, about):
    ra,rb=values
    return (ra+rb-c.load,
            (c.a-about)*ra +(c.b-about)*rb-(c.x-about)*c.load+c.couple)


def bend_between(c, at, couple_x, after=True):
    """Additional cut diagram with explicitly localized force couple."""
    if not c.a <= at <= c.b or not c.a <= couple_x <= c.b:
        raise ValueError("paper cut/couple outside support interval")
    ra,_ = reactions(c)
    active = at > couple_x or (at == couple_x and after)
    return (at-c.a)*ra - max(F(0),at-c.x)*c.load - (c.couple if active else 0)


def unilateral_label(values):
    if min(values)<0:
        return "incompatible_with_both_push_only"
    if min(values)==0:
        return "at_one_contact_boundary"
    return "both_signed_reactions_up"


CASES=(
    Case(F(-1,50),F(1,50),F(3,200),F(120),F(-12,5)),
    Case(F(-1,25),F(1,25),F(3,200),F(120),F(-12,5)),
)


class Checks(unittest.TestCase):
    def test_two_spans_manual_and_signed_balance(self):
        for c,expected in zip(CASES,((-45,165),(F(15,2),F(225,2)))):
            self.assertEqual(reactions(c),expected)
            for origin in (c.a,c.b,0,F(7,100),c.x):
                self.assertEqual(balance(c,expected,origin),(0,0))

    def test_shift_origin_without_changing_load_path(self):
        for c in CASES:
            v=F(2,3)
            shifted=Case(c.a+v,c.b+v,c.x+v,c.load,c.couple)
            self.assertEqual(reactions(c),reactions(shifted))

    def test_centered_load_and_free_couple_separate(self):
        pure=Case(F(-1,50),F(1,50),F(0),F(0),F(-12,5))
        symmetric=Case(pure.a,pure.b,F(0),F(120),F(0))
        self.assertEqual(reactions(pure),(-60,60))
        self.assertEqual(reactions(symmetric),(60,60))
        self.assertEqual(balance(pure,(-60,60),F(20)),(0,0))

    def test_effective_line_equals_force_couple_reduction(self):
        for c in CASES:
            equivalent=Case(c.a,c.b,c.x-c.couple/c.load,c.load,F(0))
            self.assertEqual(reactions(c),reactions(equivalent))

    def test_push_only_not_assumed_and_boundary(self):
        self.assertEqual(unilateral_label(reactions(CASES[0])),
                         "incompatible_with_both_push_only")
        self.assertEqual(unilateral_label(reactions(CASES[1])),"both_signed_reactions_up")
        c=CASES[0]
        touch=Case(c.a,c.b,c.b,c.load,F(0))
        self.assertEqual(unilateral_label(reactions(touch)),"at_one_contact_boundary")

    def test_different_local_bend_when_couple_is_localized(self):
        narrow,wide=CASES
        self.assertEqual(bend_between(narrow,0,0,False),F(-9,10))
        self.assertEqual(bend_between(narrow,0,0),F(3,2))
        self.assertEqual(bend_between(wide,wide.x,0),F(45,16))
        for c in CASES:
            self.assertEqual(bend_between(c,c.b,0),0)

    def test_zero_span_and_wrong_type_refused(self):
        c=CASES[0]
        for bad in (Case(c.b,c.b,c.x,c.load,c.couple),
                    Case(c.b,c.a,c.x,c.load,c.couple),
                    Case(c.a,c.b,True,c.load,c.couple)):
            with self.assertRaises(ValueError):
                reactions(bad)


if __name__=="__main__":
    for c in CASES:
        r=reactions(c)
        print("paper span mm",1000*(c.b-c.a),"signed N",*r,
              "residual N,Nm",*balance(c,r,F(0)),unilateral_label(r))
    unittest.main(verbosity=2)
