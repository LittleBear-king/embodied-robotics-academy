"""Synthetic event order; does not access registers or a device."""
from itertools import product
import unittest


def replay(top, initial, writes, horizon, policy):
    if type(top) is not int or top < 2 or type(horizon) is not int or horizon < 1:
        raise ValueError("dimensions")
    if type(initial) is not int or not 0 <= initial <= top:
        raise ValueError("initial")
    if policy not in ("zero", "turns", "direct"):
        raise ValueError("policy")
    pending = {}
    for t, value in writes:
        if (type(t) is not int or not 0 <= t < horizon or t in pending
                or type(value) is not int or not 0 <= value <= top):
            raise ValueError("write")
        pending[t] = value
    active = shadow = (None, initial)
    rows = []
    for t in range(horizon):
        phase = t % (2 * top)
        c = min(phase, 2 * top - phase)
        latch = (policy == "zero" and phase == 0
                 or policy == "turns" and phase in (0, top))
        if latch:
            active = shadow
        if t in pending:
            shadow = t, pending[t]
            if policy == "direct":
                active = shadow
        rows.append((t, c, latch, shadow, active, c < active[1]))
    return rows


class Lab(unittest.TestCase):
    def test_gold(self):
        writes = [(2, 1), (4, 3), (8, 2), (10, 0)]
        a = replay(4, 2, writes, 18, "zero")
        b = replay(4, 2, writes, 18, "turns")
        self.assertEqual([row[4] for row in a], [(None, 2)] * 8 + [(4, 3)] * 8 + [(10, 0)] * 2)
        self.assertEqual([row[4] for row in b], [(None, 2)] * 4 + [(2, 1)] * 4
                         + [(4, 3)] * 4 + [(10, 0)] * 6)
        self.assertEqual(a[8], (8, 0, True, (8, 2), (4, 3), True))
        self.assertEqual(b[4], (4, 4, True, (4, 3), (2, 1), False))
        self.assertEqual(b[12], (12, 4, True, (10, 0), (10, 0), False))
        direct = replay(4, 2, [(1, 1)], 4, "direct")
        self.assertEqual(direct[1], (1, 1, False, (1, 1), (1, 1), False))

    def test_invalid(self):
        cases = [(4, 2, [(1, 1), (1, 2)], 3, "zero"),
                 (4, 2, [(3, 1)], 3, "zero"), (4, 2, [(0, 5)], 3, "zero"),
                 (4, 2, [(False, 1)], 3, "zero"), (4, 2, [], 3, "other"),
                 (1, 1, [], 3, "zero"), (4, -1, [], 3, "turns"),
                 (4, 2, [], 0, "direct")]
        for args in cases:
            with self.assertRaises(ValueError):
                replay(*args)

    def test_history_oracle(self):
        tested = 0
        for top, policy in product((2, 3, 4), ("zero", "turns", "direct")):
            horizon = 2 * top + 1
            period = top if policy == "turns" else 2 * top
            for vals in product((None, 0, top), repeat=horizon):
                writes = [(i, v) for i, v in enumerate(vals) if v is not None]
                rows = replay(top, 1, writes, horizon, policy)
                for t, c, event, shadow, active, bit in rows:
                    cutoff = t + 1 if policy == "direct" else t // period * period
                    eligible = [(i, v) for i, v in writes if i < cutoff]
                    requested = [(i, v) for i, v in writes if i <= t]
                    self.assertEqual(active, eligible[-1] if eligible else (None, 1))
                    self.assertEqual(shadow, requested[-1] if requested else (None, 1))
                    self.assertEqual(event, policy != "direct" and t == cutoff)
                    counts = [*range(top), *range(top, 0, -1)]
                    self.assertEqual(c, counts[t % len(counts)])
                    self.assertEqual(bit, c in range(active[1]))
                tested += 1
        self.assertEqual(tested, 66339)


if __name__ == "__main__":
    unittest.main()
