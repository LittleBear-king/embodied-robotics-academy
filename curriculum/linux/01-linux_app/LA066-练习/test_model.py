import unittest
from itertools import product
from model import fixture,replay

class TestReplay(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(replay(**fixture()),[
            ("wait-ready",0,0,0),("wait-capacity",2,1,2),("wait-capacity",0,1,2),
            ("wait-capacity",1,0,2),("backoff",0,1,0),("wait-ready",1,0,1),("wait-ready",0,0,0),("wait-ready",0,0,0),
            ])
        self.assertEqual(replay(3,1,[[2,0,False]])[0],("reschedule",1,1,1))
        self.assertEqual(replay(3,1,[[1,0,False]])[0],("reschedule",1,0,1))
        with self.assertRaises(ValueError):
            replay(2,1,[[0,1,False]])
        with self.assertRaises(ValueError):
            replay(2,1,[[True,0,False]])

    def test_independent(self):
        for limit,budget in product((1,2,3),repeat=2):
            for seq in product(list(product((0,1,2),(False,True),(False,True))),repeat=3):
                rows=[]
                expected=[]
                active=pending=0
                for arrived,retire,fault in seq:
                    done=int(retire and active>0)
                    rows.append([arrived,done,fault])
                    room=limit-active+done
                    before=pending+arrived
                    take=0 if fault else min(room,budget,before)
                    status=("wait-capacity" if take==room else "backoff" if fault else
                            "reschedule" if take==budget else "wait-ready")
                    pending=before-take
                    active=limit-room+take
                    expected.append((status,take,pending,active))
                self.assertEqual(replay(limit,budget,rows),expected)
