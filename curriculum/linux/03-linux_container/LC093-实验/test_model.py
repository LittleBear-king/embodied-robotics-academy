import unittest
from itertools import product
from model import load,compare,FIELDS

D=load()
K,A=D["identity"],D["before"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        wanted=[("no_counter_change","above",(0,0,0,0)),("max","below",(2,2,0,0)),
                ("kill","below",(2,3,1,1)),("foreign",None,None),("conflict:reset",None,None)]
        for fix,want in zip(D["cases"].values(),wanted):
            self.assertEqual(compare(K,A,dict(A,**fix)),want)
        self.assertEqual(compare(K,A,dict(A,tick=20,count={})),("unproven:counter",None,None))
        self.assertEqual(compare(K,A,dict(A,tick=20,limit=9)),("conflict:limit",None,None))
        for patch in ({"tick":10},{"tick":20,"usage":False},{"tick":20,"count":dict(A["count"],high=True)}):
            with self.assertRaises(ValueError):
                compare(K,A,dict(A,**patch))

    def test_matrix(self):
        start=dict(A,count=dict.fromkeys(FIELDS,2))
        for diff in product((-1,0,1),repeat=4):
            for usage in (7,8,9):
                end=dict(start,tick=20,usage=usage,count=dict(zip(FIELDS,[2+i for i in diff])))
                if -1 in diff:
                    wanted=("conflict:reset",None,None)
                else:
                    key={0:"high",1:"max",2:"oom",3:"kill"}.get(max((i for i,v in enumerate(diff) if v),default=-1),
                                                                "no_counter_change")
                    wanted=(key,("below","at","above")[usage-7],diff)
                self.assertEqual(compare(K,start,end),wanted)

if __name__=="__main__":
    unittest.main()
