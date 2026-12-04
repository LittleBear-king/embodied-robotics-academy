"""Inert version and age ledger; no clocks, devices, or external interfaces."""
from itertools import product
import unittest


def replay(rows, ttl):
    if type(ttl) is not int or ttl < 0:
        raise ValueError("ttl")
    shadow = active = None
    ledger = []
    for t, (opportunity, write) in enumerate(rows):
        if opportunity is not None and type(opportunity) is not bool:
            raise ValueError("opportunity")
        old = shadow
        if write is not None:
            if type(write) is not int or not 0 <= write <= t or (
                    old is not None and write < old[1]):
                raise ValueError("source")
            shadow = t, write
        if opportunity is None:
            status = "unknown-opportunity"
        elif opportunity is False:
            status = "skipped"
        elif old is None or old == active:
            status = "no-new"
        elif t - old[1] > ttl:
            status = "declined-stale"
        else:
            active = old
            status = "adopted"
        age = None if active is None else t-active[1]
        ledger.append((status, shadow, active, age, age is not None and age <= ttl))
    return ledger


class Lab(unittest.TestCase):
    def test_gold(self):
        rows = [(True,0), (True,None), (False,1), (False,None), (None,4),
                (True,None), (True,5), (False,None), (True,None)]
        self.assertEqual(replay(rows, 2), [
            ("no-new",(0,0),None,None,False),
            ("adopted",(0,0),(0,0),1,True),
            ("skipped",(2,1),(0,0),2,True),
            ("skipped",(2,1),(0,0),3,False),
            ("unknown-opportunity",(4,4),(0,0),4,False),
            ("adopted",(4,4),(4,4),1,True),
            ("no-new",(6,5),(4,4),2,True),
            ("skipped",(6,5),(4,4),3,False),
            ("declined-stale",(6,5),(4,4),4,False),
        ])

    def test_boundary_and_bad(self):
        self.assertEqual(replay([(True,0),(True,None)],0)[-1],
                         ("declined-stale",(0,0),None,None,False))
        self.assertFalse(replay([(True,0),(None,None)],2)[-1][-1])
        for rows, ttl in [([], -1), ([], True), ([(0,None)],2), ([(True,1)],2),
                          ([(True,None),(True,1),(True,0)],2),
                          ([(True,False)],2)]:
            with self.assertRaises(ValueError):
                replay(rows,ttl)

    def test_independent_candidate_history(self):
        count = 0
        for plan in product(product((False,True,None),(False,True)), repeat=5):
            rows = [(gate, t if write else None) for t,(gate,write) in enumerate(plan)]
            for ttl in (0,1,2,4):
                actual = replay(rows, ttl)
                write_times = [t for t,(_,s) in enumerate(rows) if s is not None]
                for t, (_,shadow,active,age,current) in enumerate(actual):
                    candidates = [(j,max(i for i in write_times if i<j))
                                  for j in range(1,t+1) if rows[j][0] is True
                                  and any(j-ttl <= i<j for i in write_times)]
                    chosen = candidates[-1][1] if candidates else None
                    self.assertEqual(shadow, next(((i,i) for i in reversed(write_times) if i<=t),None))
                    self.assertEqual(active, None if chosen is None else (chosen,chosen))
                    self.assertEqual(age,None if chosen is None else t-chosen)
                    self.assertEqual(current, chosen is not None and chosen+ttl >= t)
                count += 1
        self.assertEqual(count,31104)


if __name__ == "__main__":
    unittest.main()
