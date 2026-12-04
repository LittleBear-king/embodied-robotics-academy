from itertools import product
import unittest
from model import fixture,inspect

class Cuts(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_reference_table(self):
        state=["protected-old-paper"]*3+["trial-eligible-paper"]+["protected-old-paper"]*2+["confirmed-new-paper"]
        self.assertEqual([inspect(self.f,i)["verdict"] for i in range(7)],state)

    def test_independent_grid(self):
        # Lookup for normal cut boundaries by allowance, before any identity overlays.
        grid=[
          "OOOOOOO",
          "OOOTOOF",
          "OOOTTTF",
          "OOOTTTF"
        ]
        meanings=dict(O="protected-old-paper",T="trial-eligible-paper",F="confirmed-new-paper",I="isolated")
        kinds=("manifest-missing","confirmation-wrong-scope","metadata-ambiguous")
        for budget,cut,old,flags in product(range(4),range(7),(False,True),list(product((False,True),repeat=3))):
            a,b,c=flags
            selected=grid[budget][cut]
            if a:
                selected="O"
            elif b and selected=="F":
                selected="O" if budget==1 else "T"
            if c or (selected=="O" and not old):
                selected="I"
            f=self.f|dict(initial_tickets=budget,old_eligible=old)
            r=inspect(f,cut,[k for k,on in zip(kinds,flags) if on])
            self.assertEqual(r["verdict"],meanings[selected])
            self.assertEqual(r["remaining"],max(0,budget-int(cut>=4)))
            self.assertFalse(r["live_after"])

    def test_observation_is_not_durable(self):
        before=inspect(self.f,5)
        after=inspect(self.f,6)
        self.assertTrue(before["health_seen"] and after["health_seen"])
        self.assertNotEqual(before["verdict"],after["verdict"])

    def test_wrong_confirmation(self):
        self.assertEqual(inspect(self.f,6,["confirmation-wrong-scope"])["verdict"],"protected-old-paper")

    def test_missing_old_not_fake_success(self):
        self.assertEqual(inspect(self.f|dict(old_eligible=False),5)["verdict"],"isolated")

    def test_invalid(self):
        for bad in (-1,True,7):
            with self.assertRaises(ValueError):
                inspect(self.f,bad)
        with self.assertRaises(ValueError):
            inspect(self.f,4,["not-a-card"])
