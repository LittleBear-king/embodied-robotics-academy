from itertools import product
import unittest
from model import fixture,replay

class TicketTest(unittest.TestCase):
    def setUp(self):
        self.c=fixture()

    def test_exhausted_and_last_ticket(self):
        p=[("choose",),("end",),("choose",),("health","B",7,"paper-B",1,True)]
        a=replay(self.c,p+[("end",),("choose",)])
        b=replay(self.c,p+[("health","B",7,"paper-B",2,True),("end",),("choose",)])
        self.assertEqual(a["history"],["B-trial","ended","B-trial","health-not-accepted","ended","A-fallback"])
        self.assertEqual((b["state"]["remaining"],b["history"][-1]),(0,"B-confirmed"))

    def test_independent_episode_count(self):
        for budget,possible,fallback,phases in product(range(5),(False,True),(False,True),
                    list(product(range(3),repeat=4))):
            events=[e for m in phases for e in [*[("choose",)]*m,("end",)]]
            got=replay(self.c|dict(limit=budget,candidate_eligible=possible,fallback_eligible=fallback),events)
            issued=min(budget,sum(m>0 for m in phases)) if possible else 0
            self.assertEqual((got["state"]["issued"],got["state"]["remaining"]),(issued,budget-issued))
            self.assertEqual(got["history"].count("B-trial"),issued)
            self.assertEqual(got["history"].count("B-in-flight"),
                             sum(m-1 for m in [m for m in phases if m>0][:issued]))
            self.assertEqual(got["history"].count("A-fallback"),sum(phases)-sum([m for m in phases if m>0][:issued])
                             if fallback else 0)

    def test_health_identity(self):
        wrong=[("A",7,"paper-B",1,True),("B",8,"paper-B",1,True),
               ("B",7,"other",1,True),("B",7,"paper-B",True,True),("B",7,"paper-B",1,False)]
        for card in wrong:
            got=replay(self.c,[("choose",),("health",*card)])
            self.assertEqual(got["history"][-1],"health-not-accepted")

    def test_no_fallback(self):
        c=self.c|dict(candidate_eligible=False,fallback_eligible=False)
        self.assertEqual(replay(c,[("choose",)])["history"],["no-qualified-slot"])

    def test_cancel_counts_and_no_pending_confirmation(self):
        r=replay(self.c,[("choose",),("choose",),("end",),("health","B",7,"paper-B",1,True)])
        self.assertEqual((r["state"]["remaining"],r["history"][1],r["history"][-1]),
                         (1,"B-in-flight","health-not-accepted"))

    def test_refuse_invalid_configuration(self):
        for change in (dict(limit=-1),dict(limit=13),dict(limit=True),dict(candidate="M")):
            with self.assertRaises(ValueError):
                replay(self.c|change,[])
