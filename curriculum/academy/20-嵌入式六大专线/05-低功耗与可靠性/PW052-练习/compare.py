from fractions import Fraction as F
from collections import Counter
import unittest


def availability(window, blocks):
    start,end=map(F,window)
    if start >= end:
        raise ValueError("empty window")
    cursor=start
    totals=dict(up=F(0),down=F(0),unknown=F(0))
    for a,b,state in blocks:
        a,b=map(F,(a,b))
        if state not in totals or a!=cursor or not a<b<=end:
            raise ValueError("invalid partition")
        totals[state]+=b-a
        cursor=b
    if cursor!=end:
        raise ValueError("missing partition")
    length=end-start
    return totals,(totals["up"]/length,(totals["up"]+totals["unknown"])/length)


def missions(horizon, records):
    horizon=F(horizon)
    if horizon <= 0:
        raise ValueError("nonpositive horizon")
    statuses={}
    for key,kind,elapsed in records:
        elapsed=F(elapsed)
        if not key or key in statuses or elapsed<0 or kind not in ("failure","stop"):
            raise ValueError("bad mission record")
        # Service must hold on [0, horizon); elapsed is time from an eligible start.
        statuses[key] = ("failure" if kind=="failure" and elapsed<horizon
                         else "success" if elapsed>=horizon else "censored")
    if not statuses:
        raise ValueError("no cohort")
    counts=Counter(statuses.values())
    n=len(statuses)
    return statuses,(F(counts["success"],n),F(n-counts["failure"],n))


class Tests(unittest.TestCase):
    def test_fast_recovery(self):
        blocks=[(10*j,10*j+9,"up") for j in range(10)]
        blocks=[part for a,b,s in blocks for part in ((a,b,s),(b,b+1,"down"))]
        self.assertEqual(availability((0,100),blocks)[1],(F(9,10),F(9,10)))
        self.assertEqual(missions(10,[(str(j),"failure",9) for j in range(10)])[1],(0,0))
        self.assertEqual(availability((0,100),[(0,80,"up"),(80,100,"down")])[1],(F(4,5),F(4,5)))
        # The second profile has only eligible starts. Down starts are not silently included.
        self.assertEqual(missions(10,[(str(j),"stop",10) for j in range(8)])[1],(1,1))

    def test_unknown_and_boundary(self):
        self.assertEqual(availability((0,100),[(0,85,"up"),(85,90,"down"),(90,100,"unknown")])[1],
                         (F(17,20),F(19,20)))
        states,bounds=missions(10,[("a","stop",10),("b","failure",9),("c","stop",8),
                                  ("d","failure",10)])
        self.assertEqual(states,{"a":"success","b":"failure","c":"censored","d":"success"})
        self.assertEqual(bounds,(F(1,2),F(3,4)))

    def test_invalid(self):
        for blocks in ([(0,2,"up")],[(0,2,"up"),(1,3,"down")],[(0,1,"up"),(2,3,"down")]):
            with self.assertRaises(ValueError):
                availability((0,3),blocks)
        for rows in ([],[("x","stop",-1)],[("x","stop",1),("x","failure",1)]):
            with self.assertRaises(ValueError):
                missions(3,rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
