import unittest
from math import lcm
from itertools import product
from fractions import Fraction as F
from audit import available_bounds, equal_tasks, floor_trim, iqm, report, uniform


def integer_replication(atoms):
    unit_count = 4 * lcm(*(F(p).denominator for _,p in atoms))
    scores = sorted(F(x) for x,p in atoms for _ in range(int(p*unit_count)))
    middle = scores[unit_count//4:3*unit_count//4]
    return sum(middle) / len(middle)


def layer_oracle(atoms):
    values = sorted({F(x) for x,_ in atoms})
    # Each upward step contributes the effective central-window mass above its threshold.
    total = values[0]
    for low,high in zip(values,values[1:]):
        p_above = sum((F(p) for x,p in atoms if x >= high), F(0))
        total += (high-low)*2*max(F(0), min(F(1,2), p_above-F(1,4)))
    return total


class TestAudit(unittest.TestCase):
    def test_report(self):
        expected = {
            "five_fraction_floor_reference": ["21/5","13/3","17/4"],
            "marginals_and_paired_delta": ["11/2","11/2","5/2"],
            "task_equal_and_row_equal": ["5","8"],
            "tail_iqm": ["5/2","3"],
            "tail_pass_at_zero": ["1","3/4"],
            "completion_bounds": ["3","15/4"],
        }
        for key,value in expected.items():
            self.assertEqual(report()[key],value)

    def test_wrong_pairing_reverses_paired_statistic_without_changing_marginals(self):
        a = [0,4,7,9]
        b = [5,6,10,-20]
        reverse = b[::-1]
        self.assertEqual(iqm(uniform(b)), iqm(uniform(reverse)))
        self.assertEqual(iqm(uniform([y-x for x,y in zip(a,b)])), F(5,2))
        self.assertEqual(iqm(uniform([y-x for x,y in zip(a,reverse)])), F(-5,2))

    def test_three_routes_over_all_tiny_vectors(self):
        tested = 0
        for n in range(1, 8):
            for values in product((-2, 0, 5), repeat=n):
                atoms = uniform(values)
                got = iqm(atoms)
                self.assertEqual(got, integer_replication(atoms))
                self.assertEqual(got, layer_oracle(atoms))
                if n % 4 == 0:
                    self.assertEqual(got, floor_trim(values))
                tested += 1
        self.assertEqual(tested, 3279)

    def test_nonuniform_and_affine(self):
        tested = 0
        for num in range(1,9):
            p = F(num,9)
            for values in product((-2,1,6), repeat=3):
                a,b,c = values
                atoms = [(a,p),(b,(1-p)/3),(c,2*(1-p)/3)]
                base = iqm(atoms)
                self.assertEqual(base, integer_replication(atoms))
                self.assertEqual(base, layer_oracle(atoms))
                self.assertEqual(iqm([(2*x-7,w) for x,w in atoms]), 2*base-7)
                self.assertEqual(iqm([(-x,w) for x,w in atoms]), -base)
                tested += 1
        self.assertEqual(tested,216)

    def test_replication_changes_target_only_if_task_weights_change(self):
        base = equal_tasks([[0,2],[8]*6])
        repeated = equal_tasks([[0,2],[8]*30])
        self.assertEqual(iqm(base), iqm(repeated))
        self.assertEqual(iqm(base), integer_replication(repeated))
        self.assertEqual(iqm(uniform([0,1,3,9,10]*4)), F(21,5))
        self.assertNotEqual(floor_trim([0,1,3,9,10]*4), floor_trim([0,1,3,9,10]))

    def test_completion_box(self):
        fixed = [-10,3,3,3,3,6,6]
        witness = [layer_oracle(uniform([x]+fixed)) for x in range(-40,7)]
        self.assertEqual(len(witness),47)
        self.assertEqual(min(witness),witness[0])
        self.assertEqual(max(witness),witness[-1])
        self.assertEqual((min(witness),max(witness)),
                         available_bounds([(-40,6)]+[(v,v) for v in fixed]))

    def test_invalid(self):
        for fn, args in [(iqm,([] ,)), (iqm, ([(1,F(1,3))],)),
                         (iqm, ([(1,F(0)),(3,F(1))],)),
                         (equal_tasks, ([[1],[]],)), (floor_trim, ([],)),
                         (available_bounds, ([(1,0)],))]:
            with self.assertRaises(ValueError):
                fn(*args)


if __name__ == "__main__":
    unittest.main()
