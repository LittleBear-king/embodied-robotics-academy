from itertools import product,permutations
import unittest
from review import Risk, summarize

def make(state="open",proof=None,owner="scribe",due=3,gate=True,key="r1"):
    return Risk(key,gate,state,owner,due,proof)

class Pack(unittest.TestCase):
    def test_grid(self):
        for state,proof,gate in product(("open","closed"),(None,"r1","r2"),(False,True)):
            card=make(state,proof,gate=gate)
            left=not(state=="closed" and proof=="r1")
            want=(("r1",) if left and gate else (),
                  ("r1",) if left else (),
                  ("r1",) if left and state=="closed" else (),
                  ("r1",) if left else ())
            self.assertEqual(summarize([card],4),want)

    def test_overdue_is_strict(self):
        for cut in (2,3):
            self.assertEqual(summarize([make()],cut)[1],())
        self.assertEqual(summarize([make()],4)[1],("r1",))
        self.assertEqual(summarize([make(gate=False)],4)[0],())

    def test_mixed_packet(self):
        cards=(make(),make("closed","r2",gate=False,key="r2"),
               make("closed","r2",due=6,gate=False,key="r3"))
        for arrangement in permutations(cards):
            self.assertEqual(summarize(arrangement,4),
                             (("r1",),("r1",),("r3",),("r1","r3")))

    def test_invalid(self):
        for cards in ([make(),make()], [make(owner="")], [make(due=True)],
                      [make(state="unknown")], [make(key="")]):
            with self.assertRaises(ValueError):
                summarize(cards,4)
