"""Synthetic threshold family; integer mV and one exact tick per row."""
from itertools import product
import unittest

def replay(rows, trip_range=(2999,3001), release_range=(3099,3101),
           hold=2, recovery=2, working=(2950,3400)):
    def interval(x):
        return (len(x)==2 and all(type(k) is int and k>=0 for k in x)
                and x[0]<=x[1])
    if (not all(interval(x) for x in (trip_range,release_range,working))
        or trip_range[1]>=release_range[0]
        or any(type(x) is not int or x<1 for x in (hold,recovery))):
        raise ValueError("invalid model")
    if not rows:
        return ("NO_WINDOW","NO_WINDOW",())
    if not all(interval(row) for row in rows):
        raise ValueError("invalid voltage interval")
    safe = ("WORK_OUTSIDE" if any(hi<working[0] or lo>working[1] for lo,hi in rows)
            else "WORK_WITHIN" if all(working[0]<=lo<=hi<=working[1] for lo,hi in rows)
            else "WORK_UNCERTAIN")
    possible=set()
    for trip, release in product(range(trip_range[0],trip_range[1]+1),
                                 range(release_range[0],release_range[1]+1)):
        # Each device's thresholds stay fixed across the entire trace.
        states={(False,0,False)}
        for lo,hi in rows:
            nxt=set()
            for active, streak, ever in states:
                yes,no = ((hi>=release,lo<release) if active else (lo<=trip,hi>trip))
                if no: nxt.add((active,0,ever))
                if yes:
                    count=streak+1
                    if count==(recovery if active else hold):
                        nxt.add((not active,0,True))
                    else:
                        nxt.add((active,count,ever))
            states=nxt
        possible.update((active,ever) for active,_,ever in states)
    ever={e for _,e in possible}
    trip=("MUST_TRIP" if ever=={True} else "NO_TRIP" if ever=={False}
          else "TRIP_UNCERTAIN")
    return trip,safe,tuple(sorted(possible))

class Tests(unittest.TestCase):
    def test_threshold_edges_and_width(self):
        self.assertEqual(replay([(2999,2999)]*2)[0],"MUST_TRIP")
        self.assertEqual(replay([(3000,3000)]*2)[0],"TRIP_UNCERTAIN")
        self.assertEqual(replay([(3002,3002)]*2)[0],"NO_TRIP")
        self.assertEqual(replay([(2998,2998),(3300,3300)])[0],"NO_TRIP")
        self.assertEqual(replay([(2998,2998),(3300,3300),(2998,2998)])[0],"NO_TRIP")
    def test_release_and_hysteresis(self):
        low=[(2999,2999)]*2
        self.assertEqual(replay(low+[(3098,3098)]*2)[2],((True,True),))
        self.assertEqual(replay(low+[(3100,3100)]*2)[2],((False,True),(True,True)))
        self.assertEqual(replay(low+[(3101,3101)]*2)[2],((False,True),))
    def test_work_range_and_unknown_evidence(self):
        self.assertEqual(replay([(2949,2949)])[0:2],("NO_TRIP","WORK_OUTSIDE"))
        self.assertEqual(replay([(2949,2950)])[0:2],("NO_TRIP","WORK_UNCERTAIN"))
        self.assertEqual(replay([(2950,2950)])[0:2],("NO_TRIP","WORK_WITHIN"))
        self.assertEqual(replay([]),("NO_WINDOW","NO_WINDOW",()))
        for rows in ([(3001,2999)], [(False,3000)]):
            with self.assertRaises(ValueError): replay(rows)

if __name__=="__main__":
    unittest.main()
