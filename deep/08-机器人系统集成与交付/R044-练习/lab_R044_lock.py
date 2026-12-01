"""Deterministic symbolic lock example: no actual processes, threads, or locks."""
from collections import namedtuple
import unittest

Trace = namedtuple("Trace", "run acquire release blocked")


def play(critical=3, medium=4, inherit=False):
    if not 1 <= critical <= 3 or not 0 <= medium <= 5:
        raise ValueError("out of scenario")
    left = {"L": 3, "M": medium, "H": 1}
    base = {"L": 1, "M": 2, "H": 3}
    owner = None
    run, acquire, release, blocked = [], [], [], []
    for tick in range(sum(left.values())):
        ready = [j for j,n in left.items() if n and (j == "L" or tick >= 1)]
        fixed = base.copy()
        if "H" in ready and owner == "L":
            ready.remove("H")
            blocked.append(tick)
            if inherit:
                fixed["L"] = base["H"]
        j = max(ready, key=fixed.__getitem__)
        current = tick, j
        if (j == "L" and left[j] == 3) or j == "H":
            assert owner is None
            owner = j
            acquire.append(current)
        run.append(j)
        left[j] -= 1
        if (j == "L" and left[j] == 3-critical) or j == "H":
            assert owner == j
            release.append((tick+1,j))
            owner = None
    return Trace(tuple(run),tuple(acquire),tuple(release),tuple(blocked))


class Tests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(play(), Trace(tuple("LMMMMLLH"),((0,"L"),(7,"H")),
                                       ((7,"L"),(8,"H")),tuple(range(1,7))))

    def test_shorten_keeps_work(self):
        short = play(critical=1)
        self.assertEqual(short, Trace(tuple("LHMMMMLL"),((0,"L"),(1,"H")),
                                     ((1,"L"),(2,"H")),()))
        self.assertCountEqual(play().run, short.run)

    def test_middle_not_lock_owner(self):
        self.assertEqual(play(medium=0).blocked, (1,2))
        self.assertEqual(len(play().blocked)-len(play(medium=0).blocked),4)
        self.assertNotIn("M", [j for _,j in play().acquire])

    def test_symbolic_inheritance(self):
        raised = play(inherit=True)
        self.assertEqual(raised, Trace(tuple("LLLHMMMM"),((0,"L"),(3,"H")),
                                      ((3,"L"),(4,"H")),(1,2)))
        self.assertCountEqual(play().run, raised.run)

    def test_ownership_and_ready(self):
        for c,m,p in ((2,3,True),(2,3,False),(1,5,True),(3,0,False)):
            tr = play(c,m,p)
            ((a_l,_),(a_h,_)), ((r_l,_),(r_h,_)) = tr.acquire, tr.release
            self.assertLessEqual(r_l,a_h)
            self.assertGreaterEqual(a_h,1)
            self.assertEqual(tuple(range(1,a_h)),tr.blocked)
            self.assertEqual(tr.run[a_l:r_l].count("L"),c)
            self.assertEqual(r_h-a_h,1)
            self.assertCountEqual(tr.run,"LLL" + "M"*m + "H")

    def test_invalid(self):
        for c,m in ((0,3),(4,2),(1,-1)):
            with self.assertRaises(ValueError):
                play(c,m)


if __name__ == "__main__":
    unittest.main(verbosity=2)
