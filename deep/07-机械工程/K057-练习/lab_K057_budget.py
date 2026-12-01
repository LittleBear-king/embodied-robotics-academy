"""Toy four-joint ledgers, exact fractions and no real interfaces."""
from fractions import Fraction as F
import unittest


def torques(inertia, accel, gravity_term, speed, drag):
    if inertia <= 0 or drag < 0:
        raise ValueError("inertia positive; drag nonnegative")
    direction = (speed > 0) - (speed < 0)
    terms = (inertia * accel, gravity_term, drag * direction)
    return terms, sum(terms), tuple(speed * x for x in terms)


def balance(inertia, start_v, end_v, gravity_term, delta_q, travel, drag):
    if inertia <= 0 or travel < abs(delta_q) or drag < 0:
        raise ValueError("invalid ideal segment")
    kinetic = F(inertia, 2) * (end_v**2 - start_v**2)
    potential = gravity_term * delta_q
    loss = drag * travel
    return kinetic, potential, loss, kinetic + potential + loss


def shaft_power(output_power, eta_drive, eta_return):
    if not 0 < eta_drive <= 1 or not 0 < eta_return <= 1:
        raise ValueError("bad directional efficiency")
    upstream = (F(output_power) / eta_drive if output_power >= 0
                else F(output_power) * eta_return)
    return upstream, upstream - output_power


class Tests(unittest.TestCase):
    def test_four_joint_snapshot(self):
        snapshots = [torques(2, 1, 3, 1, 1), torques(2, -1, 3, -1, 1),
                     torques(1, 1, 2, -1, 1), torques(1, -1, 2, 1, 1)]
        self.assertEqual([entry[1] for entry in snapshots], [6, 0, 2, 2])
        self.assertEqual([sum(entry[2]) for entry in snapshots], [6, 0, -2, 2])
        self.assertEqual(sum(x[2][2] for x in snapshots), 4)

    def test_closed_cycle_energy(self):
        first = balance(2, 0, 1, 3, F(1, 2), F(1, 2), 1)
        turn = balance(2, 1, 0, 3, F(1, 2), F(1, 2), 1)
        last = balance(2, 0, 0, 3, -1, 1, 1)
        self.assertEqual(first, (1, F(3, 2), F(1, 2), 3))
        self.assertEqual(turn, (-1, F(3, 2), F(1, 2), 1))
        self.assertEqual(last, (0, -3, 1, -2))
        self.assertEqual(tuple(map(sum, zip(first, turn, last))), (0, 0, 2, 2))

    def test_forward_and_return_loss(self):
        self.assertEqual(shaft_power(6, F(3, 4), F(1, 2)), (8, 2))
        self.assertEqual(shaft_power(-2, F(3, 4), F(1, 2)), (-1, 1))

    def test_zero_power_not_zero_torque(self):
        self.assertEqual(torques(2, 0, 3, 0, 1), ((0, 3, 0), 3, (0, 0, 0)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            balance(2, 0, 1, 3, 2, 1, 1)
        with self.assertRaises(ValueError):
            shaft_power(-2, F(3, 4), 0)
        with self.assertRaises(ValueError):
            torques(0, 0, 3, 0, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
