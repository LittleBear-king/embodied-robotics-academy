"""Offline arithmetic capacity staircase, not a benchmark or tuning tool."""
from fractions import Fraction
import sys
import unittest


def stage(offered, slots=6, capacity=4, starting=0):
    if (any(type(x) is not int for x in (offered,slots,capacity,starting))
            or min(offered, starting)<0 or min(slots,capacity)<=0):
        raise ValueError("outside synthetic contract")
    q=starting
    series=[]
    served=0
    for _ in range(slots):
        q+=offered
        n=min(q,capacity)
        q-=n
        served+=n
        series.append(q)
        if q>=6:
            break
    return {
        "goal_slots":slots,"observed_slots":len(series),
        "complete_window":len(series)==slots,"exit":q>=6,
        "arrived":offered*len(series),"served":served,"backlog":tuple(series),
        "throughput":Fraction(served,len(series)),
        "steady_candidate":len(series)==slots and q==0,
    }


class Checks(unittest.TestCase):
    def test_exact_load_stairs(self):
        a,b,c=(stage(x) for x in (2,4,5))
        self.assertEqual(tuple(x["throughput"] for x in (a,b,c)),(2,4,4))
        self.assertEqual(a["backlog"],(0,)*6)
        self.assertEqual(b["backlog"],(0,)*6)
        self.assertEqual(c["backlog"],tuple(range(1,7)))
        self.assertEqual([x["steady_candidate"] for x in (a,b,c)],[True,True,False])
        self.assertTrue(c["exit"])

    def test_early_exit_not_completed_exposure(self):
        r=stage(6)
        self.assertEqual((r["goal_slots"],r["observed_slots"],r["arrived"],r["served"]),(6,3,18,12))
        self.assertFalse(r["complete_window"])
        self.assertTrue(r["exit"])

    def test_drain_and_history(self):
        self.assertEqual(stage(2,starting=4)["backlog"], (2,0,0,0,0,0))
        self.assertEqual(stage(4,starting=2)["backlog"],(2,)*6)
        self.assertFalse(stage(4,starting=2)["steady_candidate"])

    def test_full_short_window_not_plateau_qualification(self):
        r=stage(5,slots=3)
        self.assertEqual((r["complete_window"],r["exit"],r["steady_candidate"]),(True,False,False))
        self.assertEqual((r["throughput"],r["backlog"]),(4,(1,2,3)))

    def test_nonnegative_integer_guards(self):
        for invalid in (-1, True, 1.1):
            with self.assertRaises(ValueError):
                stage(invalid)
        with self.assertRaises(ValueError):
            stage(0,slots=0)

    def test_accounting_independent_closed_form(self):
        for offer in range(8):
            for initial in range(5):
                r=stage(offer,7,4,initial)
                q=r["backlog"]
                self.assertEqual(initial+r["arrived"],r["served"]+q[-1])
                if offer<=4:
                    self.assertEqual(q,tuple(max(0,initial+(offer-4)*t) for t in range(1,len(q)+1)))
                else:
                    self.assertEqual(q,tuple(initial+(offer-4)*t for t in range(1,len(q)+1)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for offer in (2,4,5,6):
            print(offer,stage(offer))
        print("same offer 4 with initial backlog",stage(4,starting=2))
    else:
        sys.exit("use --test or no argument")
