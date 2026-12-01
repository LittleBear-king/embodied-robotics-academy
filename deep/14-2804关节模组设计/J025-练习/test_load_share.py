from fractions import Fraction as Q
import unittest
from load_share import TRIO, allocate, torques


class BranchTest(unittest.TestCase):
    def test_equal_ideal(self):
        x, forces, k = allocate(60, [("A", 600, 0), ("B", 600, 0), ("C", 600, 0)])
        self.assertEqual(x, Q(1, 30))
        self.assertEqual(list(forces.values()), [20, 20, 20])
        self.assertEqual(k, 1)

    def test_stiffness_mismatch_without_gap(self):
        x, forces, k = allocate(60, [("A", 600, 0), ("B", 600, 0), ("C", 300, 0)])
        self.assertEqual(x, Q(1, 25))
        self.assertEqual(list(forces.values()), [24, 24, 12])
        self.assertEqual(k, Q(6, 5))

    def test_sequential_activation_and_load_at_boundary(self):
        for total,value in ((6,(6,0,0)),(12,(12,0,0)),(18,(15,3,0)),
                            (36,(24,12,0)),(60,(Q(168,5),Q(108,5),Q(24,5)))):
            _, forces, k = allocate(total, TRIO)
            self.assertEqual(tuple(forces.values()), value)
            self.assertEqual(k, Q(3)*max(value)/total)

    def test_independent_displacement_sweep(self):
        for i in range(1, 181):
            x = Q(i, 3000)
            independent = {"A":600*x,"B":600*max(0,x-Q(1,50)),"C":300*max(0,x-Q(1,25))}
            self.assertEqual(allocate(sum(independent.values()), TRIO)[:2], (x,independent))

    def test_common_shift_preserves_forces(self):
        shifted = [(name,k,Q(gap)+Q(1,100)) for name,k,gap in TRIO]
        for total in (6,18,36,60):
            x, f, k = allocate(total, TRIO)
            self.assertEqual(allocate(total, shifted), (x+Q(1,100), f, k))

    def test_external_balance_and_zero(self):
        self.assertEqual(sum(torques(60)),0)
        self.assertEqual(torques(60),(Q(3,5),Q(9,5),Q(-12,5)))
        self.assertEqual(allocate(0,TRIO), (0,{"A":0,"B":0,"C":0},None))

    def test_reject_outside_domain(self):
        for load,branches in ((-1,TRIO),(1,[]),(1,[("a",0,0)]),
                              (1,[("a",1,-1)]),(1,[("a",1,0),("a",2,0)])):
            with self.assertRaises(ValueError):
                allocate(load,branches)
