import unittest
from itertools import product
from gate_model import Card, Decision, decide

AXES = ("identity","baseline","risk","plan","review")
def make(states):
    return tuple(Card("paper-A",g,s) for g,s in zip(AXES,states))

class Review(unittest.TestCase):
    def test_independent_worlds(self):
        worlds = tuple(product((False,True),repeat=5))
        controls = ("verified","contrary","unresolved")
        grades = {frozenset((False,)):"dossier_blocked",frozenset((False,True)):"dossier_pending",
                  frozenset((True,)):"submit_for_review"}
        totals = [0,0,0]
        for states in product(controls,repeat=5):
            for note in ("","synthetic handoff notation"):
                allowed = [w for w in worlds if all(s=="unresolved" or (s=="verified")==bit
                           for s,bit in zip(states,w))]
                grade = grades[frozenset(all(w) for w in allowed)]
                result = decide("paper-A", make(states), note)
                self.assertEqual(result.label,grade)
                self.assertEqual(result.power_authority,"prohibited")
                self.assertEqual(result.note,note)
                totals[("dossier_blocked","dossier_pending","submit_for_review").index(grade)] += 1
        self.assertEqual(totals,[422,62,2])

    def test_simultaneous_lists(self):
        report = decide("paper-A",make(("verified","contrary","unresolved","verified","unresolved")))
        self.assertEqual(report,Decision("dossier_blocked",("baseline",),("risk","review"),"prohibited",""))
        self.assertEqual(decide("paper-A",make(("verified",)*4)).pending,("review",))
        self.assertEqual(decide("paper-A",make(("verified",)*5)).power_authority,"prohibited")

    def test_scope_and_duplicate_rejected(self):
        good = make(("verified",)*5)
        for bad in (list(good),good+good[:1],(Card("paper-B","review","verified"),),
                    (Card("paper-A","power","verified"),),(Card("paper-A","plan","yes"),)):
            with self.assertRaises(ValueError):
                decide("paper-A",bad)

    def test_no_order_or_note_override(self):
        good = make(("verified",)*5)
        self.assertEqual(decide("paper-A",good),decide("paper-A",good[::-1]))
        self.assertEqual(decide("paper-A",good,"paper annotation").power_authority,"prohibited")
        self.assertEqual(decide("paper-A",()).pending,AXES)

if __name__ == "__main__":
    unittest.main()
