from itertools import product
from unittest import TestCase
from paper_faults import Decision, Evidence, Faults, Truth, make_paper_case, read

def reference(e):
    allowed={(False,False,False),(False,True,False),(True,False,False),(True,True,False),(True,True,True)}
    sets=[{False,True} if v is None else {v} for v in (e.closed,e.present,e.held)]
    compatible=set(product(*sets))&allowed
    reasons=dict(zip(('feedback_missing','presence_unproved','retention_unproved'),
                     (e.closed,e.present,e.held)))
    notes={k for k,v in reasons.items() if v is None}
    notes|={k for k,v in zip(('not_closed','target_absent','not_retained'),
                           (e.closed,e.present,e.held)) if v is False}
    if not compatible:
        return Decision('conflicting_evidence',frozenset(notes|{'model_contradiction'}))
    if not notes:
        return Decision('paper_verified',frozenset())
    if len([s for s in sets if s=={False}]):
        return Decision('confirmed_issue',frozenset(notes))
    return Decision('unconfirmed',frozenset(notes))

class PaperFaults(TestCase):
    def test_same_observation_different_worlds(self):
        a,seen_a=make_paper_case(Faults(True,False,False),see_hold=False)
        b,seen_b=make_paper_case(Faults(True,True,False),see_hold=False)
        self.assertNotEqual(a,b)
        self.assertEqual(seen_a,seen_b)
        self.assertEqual(read(seen_a).disposition,'unconfirmed')
        self.assertEqual(read(Evidence(None,True,True)).disposition,'unconfirmed')
        self.assertEqual(read(Evidence(True,True,False)),
                         Decision('confirmed_issue',frozenset({'not_retained'})))
        self.assertEqual(read(Evidence(True,False,True)).disposition,'conflicting_evidence')

    def test_factorial_fault_and_visibility_matrix(self):
        n=0
        for lost,jam,absent,p,h in product((False,True),repeat=5):
            truth,obs=make_paper_case(Faults(lost,jam,absent),p,h)
            expected = (
                (True,True,True),(True,False,False),
                (False,True,False),(False,False,False)
            )[2*int(jam)+int(absent)]
            self.assertEqual(truth,Truth(*expected))
            self.assertEqual(obs,Evidence(expected[0] if not lost else None,
                                          expected[1] if p else None, expected[2] if h else None))
            self.assertEqual(read(obs),reference(obs))
            self.assertEqual(read(obs).disposition=='paper_verified',
                             (not lost and not jam and not absent and p and h))
            n+=1
        self.assertEqual(n,32)

    def test_independent_possible_worlds(self):
        for triple in product((True,False,None),repeat=3):
            self.assertEqual(read(Evidence(*triple)),reference(Evidence(*triple)))
        with self.assertRaises(ValueError): read(Evidence(1,True,True))
        with self.assertRaises(ValueError): make_paper_case(Faults(True,False,1))
