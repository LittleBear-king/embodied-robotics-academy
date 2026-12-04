from itertools import permutations, product
import unittest
from bracket import Card, review

def row(role, tick, error, **kwargs):
    return Card(**(dict(role=role,tick=tick,error=error,window="paper",
                         chain="chain-one",reference="check-a")|kwargs))

class Qualification(unittest.TestCase):
    def test_grid(self):
        near = {-1,0,1}
        target = {-2,-1,0,1,2}
        for start, subject, end in product(range(-3,4),repeat=3):
            expected = ("chain-question" if not {start,end} <= near else
                        "subject-within" if subject in target else "subject-outside")
            self.assertEqual(review([row("before",1,start),row("subject",2,subject),
                                     row("after",3,end)]),expected)

    def test_replay_and_missing(self):
        cards = [row("before",1,0),row("subject",2,3),row("after",3,0)]
        for bag in permutations(cards * 2):
            self.assertEqual(review(bag),"subject-outside")
        for i in range(3):
            self.assertEqual(review(cards[:i]+cards[i+1:]),"pending")

    def test_wrong_window_reference_and_chain(self):
        cards = [row("before",1,0),row("subject",2,3)]
        for field in ("window","reference","chain"):
            self.assertEqual(review([*cards,row("after",3,0,**{field:"wrong"})]),"pending")

    def test_equal_or_outside_interval_and_bad_cards(self):
        cards = [row("before",1,0),row("subject",2,3)]
        for t in (0,1,2):
            self.assertEqual(review([*cards,row("after",t,0)]),"pending")
        self.assertEqual(review([*cards,row("after",3,True)]),"invalid")
        self.assertEqual(review([*cards,row("after",3,0),row("after",4,0)]),"invalid")
        self.assertEqual(review([*cards,row("after",3,1),row("extra",4,0)]),"invalid")
