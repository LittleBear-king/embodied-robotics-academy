from itertools import product
import unittest
from boot_plan_model import Event, Audit, inspect

SEQ = ("prepare","register","handoff")
RUN = "paper"

def records(values):
    return tuple(Event(RUN,phase,t) for phase,t in zip(SEQ,values) if t is not None)

class Review(unittest.TestCase):
    def test_named_timelines(self):
        self.assertEqual(inspect(RUN,records((1,3,4))[::-1],False),Audit("synthetic_chain",(),()))
        self.assertEqual(inspect(RUN,records((2,2,4)),True).result,"order_violation")
        self.assertEqual(inspect(RUN,records((1,None,3)),False),
                         Audit("unresolved",("register",),()))
        self.assertEqual(inspect(RUN,records((1,None,3)),True),
                         Audit("not_established_in_window",("register",),()))
        self.assertEqual(inspect(RUN,records((3,None,2)),False),
                         Audit("order_violation",("register",),()))
        self.assertEqual(inspect(RUN,records((0,1,5)),False),Audit("observed_late",(),("handoff",)))
        self.assertEqual(inspect(RUN,records((5,None,4)),True),
                         Audit("order_violation",("register",),("prepare",)))

    def test_independent_slot_scan(self):
        counts = {}
        for vector in product((None,0,1,2,3,4,5), repeat=3):
            for covered in (False,True):
                projection = [i for i,value in enumerate(vector) if value is not None]
                slots = [[i for i,value in enumerate(vector) if value == tick] for tick in range(6)]
                walk = [i for group in slots for i in group]
                expected = "synthetic_chain"
                if any(len(group) > 1 for group in slots) or walk != projection:
                    expected = "order_violation"
                elif slots[5]:
                    expected = "observed_late"
                elif len(projection) != 3:
                    expected = "not_established_in_window" if covered else "unresolved"
                self.assertEqual(inspect(RUN,records(vector),covered).result,expected)
                counts[expected] = counts.get(expected,0)+1
        self.assertEqual(counts,{"order_violation":518, "observed_late":56,
                                 "not_established_in_window":46, "unresolved":46,
                                 "synthetic_chain":20})

    def test_boundary_not_feasibility(self):
        self.assertEqual(inspect(RUN,records((3,None,4)),False).result,"unresolved")
        self.assertEqual(inspect(RUN,(),True).missing,SEQ)
        self.assertEqual(inspect(RUN,records((0,1,4)),True).result,"synthetic_chain")

    def test_rejects_mixed_or_malformed(self):
        good = records((0,1,2))
        for bad in (list(good), good + good[:1], (Event("other","prepare",0),),
                    (Event(RUN,"ready",0),), (Event(RUN,"prepare",True),),
                    (Event(RUN,"prepare",-1),), (Event(RUN,"prepare",6),)):
            with self.assertRaises(ValueError):
                inspect(RUN,bad,False)

if __name__ == "__main__":
    unittest.main()
