import itertools
import unittest
from model import load, review


class StartupTests(unittest.TestCase):
    def test_fixed(self):
        c = load()
        for mode, wanted in [("in-time", "paper-ready"), ("too-late", "late")]:
            rows = [list(r) for r in c["events"]]
            rows[-1][2] = c["modes"][mode]
            self.assertEqual(review(c["contract"], rows), (wanted, 0))

    def test_matrix(self):
        phases = ["spawn", "init", "ready", "probe"]
        c = load()["contract"]
        for ticks in itertools.product((1, 4, 5, 9, 10), repeat=4):
            for mask in range(16):
                rows = [[8, phase, tick, c["roles"][phase]] for i, (phase, tick) in enumerate(zip(phases, ticks)) if mask & (1 << i)]
                dependent_edges = (ticks[0] <= ticks[1], ticks[1] <= ticks[2], ticks[2] <= ticks[3])
                wanted = "hold" if mask != 15 else "bad-order" if not all(dependent_edges) else "late" if ticks[3] > 9 else "paper-ready"
                self.assertEqual(review(c, rows), (wanted, 0))

    def test_scope_and_conflict(self):
        data = load()
        c, r = data["contract"], data["events"]
        for rows, wanted in [
            (r[:-1] + [[7, "probe", 8, "reviewer"]], ("hold", 1)),
            (r[:-1] + [[8, "probe", 8, "worker"]], ("hold", 1)),
            (r + [[8, "ready", 5, "worker"]], ("conflict", 0)),
            (list(reversed(r)), ("paper-ready", 0)),
            (r + [[7, "ready", 1, "worker"]], ("paper-ready", 1)),
        ]:
            self.assertEqual(review(c, rows), wanted)
