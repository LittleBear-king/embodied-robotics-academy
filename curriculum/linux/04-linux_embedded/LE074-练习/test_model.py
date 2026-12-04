from itertools import product
import unittest
from model import fixture,run

class DeskTests(unittest.TestCase):
    def setUp(self):
        self.c=fixture()

    def test_reference(self):
        a,b=run(self.c,False),run(self.c,True)
        self.assertEqual((a["unlock"],a["response"],a["blocked"],a["met"]),(9,8,7,False))
        self.assertEqual((b["unlock"],b["response"],b["blocked"],b["met"]),(4,3,2,True))
        self.assertEqual(a["trace"].count("medium"),b["trace"].count("medium"))
        self.assertEqual(len(a["trace"]),len(b["trace"]))
        last=lambda trace: max(i+1 for i,v in enumerate(trace) if v=="medium")
        self.assertEqual((last(a["trace"]),last(b["trace"])),(7,10))

    def test_closed_form_independent(self):
        for l,m,h,b in product(range(2,7),range(1,7),range(1,4),range(1,10)):
            c=self.c|dict(low=l,medium=m,high=h,deadline=b)
            for inherit in (False,True):
                wait=(l-1)+(0 if inherit else m-1)
                result=run(c,inherit)
                self.assertEqual(result["blocked"],wait)
                self.assertEqual(result["unlock"],2+wait)
                self.assertEqual(result["finish"],2+wait+h)
                self.assertEqual(result["met"],wait+h<=b)

    def test_urgent_is_not_removed(self):
        a=run(self.c|dict(urgent=2),True)
        self.assertEqual((a["unlock"],a["response"],a["blocked"]),(6,5,4))
        self.assertFalse(a["met"])

    def test_no_conflict_and_no_middle(self):
        c=self.c|dict(low=1)
        self.assertIsNone(run(c,True)["request"])
        self.assertEqual(run(c,True)["response"],run(c,False)["response"])
        c=self.c|dict(medium=0)
        self.assertEqual(run(c,True),run(c,False))

    def test_release_boundary(self):
        c=self.c|dict(deadline=3)
        self.assertTrue(run(c,True)["met"])
        self.assertFalse(run(c|dict(deadline=2),True)["met"])

    def test_invalid_inputs(self):
        for change in (dict(low=0),dict(high=True),dict(urgent_release=-1),dict(deadline=False)):
            with self.assertRaises(ValueError):
                run(self.c|change,True)
