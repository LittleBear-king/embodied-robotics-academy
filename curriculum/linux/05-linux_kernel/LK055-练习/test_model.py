import itertools
import unittest
from model import PaperSoft, report

class TestBudget(unittest.TestCase):
    def test_cases(self):
        x=report()
        r=x["carry"]
        self.assertEqual(r[3]["result"],{"served":["A"],"unused":0,"remaining":2,"marked_types":["rx","tick"]})
        self.assertEqual(r[-1]["result"]["served"],["B","C"])
        self.assertEqual(r[-1]["state"]["covered_marks"],1)
        self.assertEqual(x["first"][-1]["state"]["served"]["C"]["wait"],6)
        self.assertEqual(x["round"][-1]["state"]["served"]["C"]["wait"],3)
        self.assertEqual(x["scope"][-1]["state"]["queue"]["P"]["rx"],["A"])
        self.assertEqual(x["scope"][3]["result"]["unused"],2)
        self.assertFalse(x["wait_only"][-1]["state"]["served"])

    def test_first_budget_grid(self):
        n=0
        for a,b,k in itertools.product(range(7),range(7),range(9)):
            a_ids=[f"a{i}" for i in range(a)]
            b_ids=[f"b{i}" for i in range(b)]
            x=PaperSoft("first")
            for v,keys in (("rx",a_ids),("tick",b_ids)):
                for key in keys:
                    x.raise_one(0,"P",v,key)
            row=x.service(1,"P",k,"exit")
            expected=(a_ids+b_ids)[:k]
            self.assertEqual(row["served"],expected)
            self.assertEqual(row["remaining"],max(0,a+b-k))
            self.assertEqual(row["unused"],max(0,k-a-b))
            self.assertEqual(x.covered_marks,max(0,a-1)+max(0,b-1))
            n+=1
        self.assertEqual(n,441)

    def test_round_cursor_persists(self):
        x=PaperSoft("round")
        for k,v in (("a","rx"),("b","rx"),("c","tick"),("d","tick")):
            x.raise_one(0,"P",v,k)
        out=[x.service(i,"P",1,"worker")["served"][0] for i in range(1,5)]
        self.assertEqual(out,["a","c","b","d"])

    def test_budget_zero_is_not_lost(self):
        x=PaperSoft("first")
        x.raise_one(1,"P","tick","a")
        q=x.service(2,"P",0,"exit")
        self.assertEqual(q["remaining"],1)
        self.assertEqual(q["marked_types"],["tick"])
        self.assertFalse(x.served)

    def test_ownership_and_conservation(self):
        x=PaperSoft("round")
        for args in ((0,"P","rx","a"),(1,"Q","tick","b"),(2,"P","tick","c"),(3,"Q","tick","d")):
            x.raise_one(*args)
        x.service(4,"Q",1,"exit")
        x.service(5,"P",2,"worker")
        rest={i for q in x.queue.values() for ids in q.values() for i in ids}
        self.assertFalse(rest & x.served.keys())
        self.assertEqual(rest | x.served.keys(), x.arrivals.keys())
        self.assertEqual(rest,{"d"})

    def test_rejected_no_mutation(self):
        x=PaperSoft("round")
        x.raise_one(1,"P","tick","a")
        old=x.state()
        for f,params in ((x.raise_one,(2,"Q","rx","a")),(x.raise_one,(0,"Q","rx","b")),
                         (x.service,(3,"Q",False,"exit")),(x.service,(3,"P",1,"other"))):
            with self.assertRaises(ValueError):
                f(*params)
            self.assertEqual(x.state(),old)

if __name__=="__main__":
    unittest.main()
