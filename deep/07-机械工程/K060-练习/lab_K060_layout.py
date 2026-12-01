"""Paper layout review: exact ledger and aligned snapshots, no real ratings."""
from fractions import Fraction as F
import unittest

MASS_ROWS = (("body", 4, 0, 0), ("battery", 1, -1, 0),
             ("FL", 1, 1, 1), ("FR", 1, 1, -1),
             ("RL", 1, -1, 1), ("RR", 1, -1, -1))
JOINTS = ("FL", "FR", "RL", "RR")


def balance(expected, rows):
    names = [name for name, *_ in rows]
    if set(names) != set(expected) or len(names) != len(set(names)):
        raise ValueError("missing, unknown or duplicated mass row")
    if any(m <= 0 for _, m, _, _ in rows):
        raise ValueError("positive synthetic mass required")
    total = sum(F(row[1]) for row in rows)
    if total == 0:
        raise ValueError("empty ledger")
    return total, *(sum(F(row[1])*row[i] for row in rows)/total for i in (2, 3))


def instant(rows):
    if set(rows) != set(JOINTS):
        raise ValueError("snapshot must cover all four counterparts")
    # Defined classroom envelope, not a real drive curve.
    margins = {key: 8-abs(tau)-abs(speed) for key, (tau, speed) in rows.items()}
    power = sum(tau*speed for tau, speed in rows.values())
    return margins, power


class Tests(unittest.TestCase):
    names = tuple(row[0] for row in MASS_ROWS)
    a = dict(zip(JOINTS, [(5, 2), (4, 1), (2, 1), (1, 0)]))
    b = dict(zip(JOINTS, [(2, 1), (4, 5), (-3, 2), (1, 0)]))

    def test_base_mass_and_center(self):
        self.assertEqual(balance(self.names, MASS_ROWS), (9, F(-1, 9), 0))

    def test_offset_payload_and_unknown_rejected(self):
        payload = ("payload", 3, 1, 0)
        self.assertEqual(balance((*self.names, "payload"), (*MASS_ROWS, payload)),
                         (12, F(1, 6), 0))
        for rows in (MASS_ROWS[:-1], (*MASS_ROWS, MASS_ROWS[-1])):
            with self.assertRaises(ValueError):
                balance(self.names, rows)

    def test_same_tick_peak_and_signed_power(self):
        self.assertEqual(instant(self.a), (dict(zip(JOINTS, [1, 3, 5, 7])), 16))
        self.assertEqual(instant(self.b), (dict(zip(JOINTS, [5, -1, 3, 7])), 16))

    def test_cross_tick_maxima_not_a_snapshot(self):
        self.assertEqual(instant(self.a)[1], 16)
        per_leg_max = sum(max(self.a[k][0]*self.a[k][1],
                              self.b[k][0]*self.b[k][1]) for k in JOINTS)
        self.assertEqual(per_leg_max, 32)

    def test_incomplete_snapshot_rejected(self):
        with self.assertRaises(ValueError):
            instant({"FL": (5, 2)})


if __name__ == "__main__":
    unittest.main(verbosity=2)
