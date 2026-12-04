import unittest
from itertools import product,combinations_with_replacement
from model import fixture,run

class TestDeadline(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        self.assertEqual(run(**f),("expired",10,[(3,"interrupt",7),(7,"interrupt",3)]))
        self.assertEqual(run(**f,renew=True),("ready",11,[(3,"interrupt",7),(7,"interrupt",7),(11,"ready",7)]))
        self.assertEqual(run(0,5,[[5,"ready",0]]),("expired",5,[]))
        self.assertEqual(run(0,5,[[4,"interrupt",4],[4,"ready",0]])[0:2],("expired",8))
        self.assertEqual(run(0,5,[[2,"cancel",0],[3,"ready",0]])[0:2],("cancel",2))
        self.assertEqual(run(0,0,[[0,"ready",0]])[0:2],("expired",0))
        with self.assertRaises(ValueError):
            run(0,5,[[3,"interrupt",0],[1,"ready",0]])
        with self.assertRaises(ValueError):
            run(0,5,[[3,"ready",1]])

    def test_grid(self):
        for deadline in range(1,7):
            for left,right,tail in combinations_with_replacement(range(8),3):
                for c,d in product(range(3),repeat=2):
                    events=[[left,"interrupt",c],[right,"interrupt",d],[tail,"ready",0]]
                    earliest=max(right,left+c)+d
                    expected=("expired",deadline)
                    if left<deadline and left+c>deadline:
                        expected=("expired",left+c)
                    elif left+c<deadline and right<deadline and earliest>deadline:
                        expected=("expired",earliest)
                    elif max(tail,earliest)<deadline:
                        expected=("ready",max(tail,earliest))
                    self.assertEqual(run(0,deadline,events)[:2],expected)
