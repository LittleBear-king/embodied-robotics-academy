"""Device-free exact energy ledger for one fictional element."""
from fractions import Fraction as F
from itertools import product
import unittest


def estimate(window, segments, events):
    """Time: us; current: A; resistance: ohm; event energy: uJ."""
    if type(window) is not int or window <= 0:
        raise ValueError("window")
    cursor = 0
    cond = F(0)
    for a, b, current, resistance in segments:
        if (type(a) is not int or type(b) is not int or not a == cursor < b <= window
                or type(current) not in (F, int) or type(resistance) not in (F, int)
                or resistance < 0 or resistance == 0 and current != 0):
            raise ValueError("segment")
        cond += (b-a)*current**2*resistance
        cursor = b
    if cursor != window:
        raise ValueError("missing coverage")
    switch = F(0)
    seen = set()
    for t, kind, energy in events:
        if (type(t) is not int or not 0 <= t < window or t in seen
                or kind not in ("on", "off") or type(energy) not in (F, int)
                or energy < 0):
            raise ValueError("event")
        seen.add(t)
        switch += energy
    return cond, switch, cond/window, switch/window, (cond+switch)/window


class Lab(unittest.TestCase):
    def test_gold(self):
        segments = [(0, 4, 3, F(1,2)), (4, 7, -1, F(1,2)), (7, 10, 0, 0)]
        events = [(0, "on", 2), (7, "off", 1)]
        self.assertEqual(estimate(10, segments, events),
                         (F(39,2), F(3), F(39,20), F(3,10), F(9,4)))
        self.assertEqual(estimate(10, segments, []),
                         (F(39,2), F(0), F(39,20), F(0), F(39,20)))
        self.assertEqual(estimate(10, [(0,10,0,0)], events),
                         (F(0), F(3), F(0), F(3,10), F(3,10)))

    def test_rejections(self):
        good = [(0, 4, -3, 1)]
        for window, seg, ev in [
            (0, [], []), (4, [(0, 3, 1, 1)], []),
            (4, [(0, 1, 1, 1), (2, 4, 1, 1)], []),
            (4, [(0, 3, 1, 1), (2, 4, 1, 1)], []),
            (4, [(0, 4, 1, -1)], []),
            (4, [(0, 4, 1, 0)], []),
            (4, good, [(4, "off", 1)]),
            (4, good, [(0, "off", 1), (0, "on", 2)]),
            (4, good, [(2, "off", -1)]),
            (4, good, [(2, "other", 1)]),
        ]:
            with self.assertRaises(ValueError):
                estimate(window, seg, ev)

    def test_tick_term_oracle(self):
        count = 0
        for values, r, on, off in product(product((-2,0,2), repeat=4),
                                           (F(1,4), F(1,2)), (0,1), (0,2)):
            s = [(t, t+1, i, r) for t, i in enumerate(values)]
            events = [(t, k, e) for t,k,e in [(0,"on",on),(3,"off",off)] if e]
            result = estimate(4, s, events)
            # Every nonzero current has magnitude two. Independently count
            # its visits rather than summing squared segment currents.
            cond = (4-values.count(0))*4*r
            self.assertEqual(result, (cond, on+off, cond/4, F(on+off,4),
                                      (cond+on+off)/4))
            merged = []
            for t,i in enumerate(values):
                if merged and merged[-1][2] == i:
                    a, _, _, _ = merged[-1]
                    merged[-1] = a,t+1,i,r
                else:
                    merged.append((t,t+1,i,r))
            self.assertEqual(estimate(4, merged, events), result)
            count += 1
        self.assertEqual(count,648)


if __name__ == "__main__":
    unittest.main()
