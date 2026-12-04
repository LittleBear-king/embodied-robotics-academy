import unittest
from itertools import product
from model import load,replay

D = load()

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(replay(D,D["events"]),(2,{"recipe":3},{"task":4},[
            ("deny_root",None),("stored",3),("deny_budget",None),("read",3),
            ("new_epoch",2),("foreign",None),("absent",None),("read",3),
            ("stored",4),("deny_root",None)
        ]))
        self.assertEqual(replay(D,D["events"][:4])[:3],(1,{"recipe":3},{"task":3}))
        self.assertEqual(replay(D,D["events"][:5])[:3],(2,{"recipe":3},{}))
        self.assertEqual(replay(D,[["restart",2,"","",0]])[3],[("foreign",None)])
        for row in [["read",1,"unknown","task",0],["write",1,"temp","task",0],
                    ["restart",1,"root","",0],["read",True,"temp","task",0]]:
            with self.assertRaises(ValueError):
                replay(D,[row])
        with self.assertRaises(ValueError):
            replay(dict(D,root_mode="rw"),[])

    def test_capacity(self):
        for limit,first,second,replacement,restart in product(range(8),range(1,8),range(1,8),range(1,8),(False,True)):
            state, unrelated = (first if first<=limit else 0),0
            if state+second<=limit:
                unrelated=second
            size = replacement if replacement+unrelated<=limit else state
            rows=[["write",1,"temp","task",first],
                  ["write",1,"temp","extra",second],
                  ["write",1,"temp","task",replacement]]
            wanted={k:v for k,v in (("task",size),("extra",unrelated)) if v}
            if restart:
                rows.append(["restart",1,"","",0])
                wanted={}
            epoch,root,temp,_=replay(dict(D,temp_limit=limit),rows)
            self.assertEqual((epoch,root,temp),(2 if restart else 1,{"recipe":3},wanted))

if __name__=="__main__":
    unittest.main()
