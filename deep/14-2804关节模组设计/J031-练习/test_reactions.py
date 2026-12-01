from dataclasses import replace
from fractions import Fraction as Q
import unittest
from reactions import Case, Result, NARROW, WIDE, solve, balance


class SupportTests(unittest.TestCase):
    def test_witness_values_and_arbitrary_origins(self):
        for c,ra,rb in ((NARROW,(120,Q(-599,6),Q(145,3)),(0,Q(2099,6),Q(-685,3))),
                        (WIDE,(120,Q(151,9),Q(-250,9)),(0,Q(2099,9),Q(-1370,9)))):
            r=solve(c)
            self.assertEqual(r,Result(ra,rb,(Q(".16"),0,0)))
            for o in ((0,0,0),(c.b,0,0),(".02","-.05",".12"),(8,-5,1)):
                self.assertEqual(balance(c,r,o),((0,0,0),(0,0,0)))

    def test_move_x_datum_but_not_geometry(self):
        c=NARROW
        shifted=replace(c,a=Q("1.2"),b=c.b+Q("1.2"),location=("1.285",".008","-.010"))
        self.assertEqual(solve(c),solve(shifted))

    def test_force_axis_convention_flips_transverse_pair(self):
        c=NARROW
        # Rotate 180 degrees about x: y,z projections of forces, positions and couples reverse.
        reflected=replace(c,location=(".085","-.008",".010"),
                          force=(-120,250,-180),couple=(".9","-.4",".7"))
        rr=solve(reflected)
        r=solve(c)
        self.assertEqual(rr.ra,(r.ra[0],-r.ra[1],-r.ra[2]))
        self.assertEqual(rr.rb,(r.rb[0],-r.rb[1],-r.rb[2]))
        self.assertEqual(rr.drive_couple,r.drive_couple)

    def test_axial_locator_swaps_axial_only(self):
        a=solve(NARROW)
        b=solve(replace(NARROW,locating="B"))
        self.assertEqual((b.ra[0],b.rb[0]),(0,120))
        self.assertEqual(a.ra[1:],b.ra[1:])
        self.assertEqual(a.rb[1:],b.rb[1:])

    def test_two_reactions_cannot_balance_torque_about_axis(self):
        pr=Case(0,Q(".050"),(0,0,0),(0,0,0),(2,0,0))
        r=solve(pr)
        self.assertEqual(r,Result((0,0,0),(0,0,0),(-2,0,0)))
        self.assertEqual(balance(pr,replace(r,drive_couple=(0,0,0)),(1,2,3))[1],(2,0,0))

    def test_invalid_roles_and_centers(self):
        for c in (replace(NARROW,locating="both"),replace(NARROW,b=0),replace(NARROW,b=-1)):
            with self.assertRaises(ValueError):
                solve(c)
