from itertools import product,permutations
import unittest
from substitute import Card, assess

AXES=("board","part","role","profile")
CHOICES=(("b1","b2","b3",None),("p0","p1",None),
         ("r0","r1",None),("c0","c1",None))

def paper(*vals):
    return tuple(Card(k,v,"duck-paper","rev-pinned")
                 for k,v in zip(AXES, vals) if v is not None)

class Compatibility(unittest.TestCase):
    def test_all_cells(self):
        good={("b1","p0","r0","c0"),("b1","p1","r0","c0"),("b2","p1","r1","c1")}
        bad={("b2","p1","r0","c0")}
        for vals in product(*CHOICES):
            want = ("pending" if None in vals else "review" if vals in good
                    else "incompatible" if vals in bad else "unlisted")
            self.assertEqual(assess(paper(*vals)),want)

    def test_same_part_different_board(self):
        x=paper("b1","p1","r0","c0")
        y=paper("b2","p1","r0","c0")
        self.assertEqual(assess(x),"review")
        self.assertEqual(assess(y),"incompatible")
        for rows in permutations(y):
            self.assertEqual(assess(rows+y),"incompatible")

    def test_scope_and_conflict(self):
        obs=paper("b2","p1","r0","c0")
        self.assertEqual(assess((*obs[1:],Card("board","b1","duck-paper","old"))),
                         "pending")
        self.assertEqual(assess((*obs[1:],Card("board","b2","alien","rev-pinned"))),
                         "pending")
        self.assertEqual(assess((*obs,Card("board","b1","duck-paper","rev-pinned"))),
                         "invalid")
        self.assertEqual(assess((Card("board","","duck-paper","rev-pinned"),)),"invalid")
        self.assertEqual(assess((Card("note","x","duck-paper","rev-pinned"),)),"invalid")
