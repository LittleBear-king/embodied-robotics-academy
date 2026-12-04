from itertools import product
import unittest
from model import decide, fixture

class TestReadiness(unittest.TestCase):
    def setUp(self):
        f=fixture()
        self.c=f["context"]
        self.s=f["scenes"]
        self.r=self.s["ready"]["receipt"]

    def test_scenes(self):
        self.assertEqual({n:decide(self.c,s) for n,s in self.s.items()},
          {"only-process":"pending-receipt","old-epoch":"reject-receipt-epoch",
           "ready":"ready-at-query","stale":"stale-receipt","wrong-role":"reject-receipt-device",
           "expired":"expired-attempt","unbound":"pending-gates"})

    def test_time_independent_set(self):
        times=range(9,23)
        legal=set()
        for measured in times:
            for sent in range(10,measured+1):
                for query in range(measured,min(20,measured+3)+1):
                    legal.update((query,sent,measured,seen) for seen in range(measured,query+1))
        for q,s,m,w in product(times,repeat=4):
            scene=dict(at=q,process=True,bound=True,receipt=self.r | dict(sent=s,measured=m,seen=w))
            self.assertEqual(decide(self.c,scene)=="ready-at-query",(q,s,m,w) in legal)

    def test_identity_independent_grid(self):
        fields=["epoch","config","device","clock","request"]
        mapping=lambda i,k: (self.c[k],None,"wrong")[i]
        for states in product(range(3),repeat=len(fields)):
            card=self.r | {k:mapping(i,k) for i,k in zip(states,fields)}
            got=decide(self.c,dict(at=17,process=True,bound=True,receipt=card))
            self.assertEqual(got=="ready-at-query",sum(i!=0 for i in states)==0)

    def test_evidence_eras(self):
        s=self.s["ready"]
        for p,b,k in product((True,False,None),repeat=3):
            got=decide(self.c,s | dict(process=p,bound=b,receipt=self.r|dict(valid=k)))
            self.assertEqual(got=="ready-at-query",(p,b,k)==(True,True,True))

    def test_inclusive_but_not_forever(self):
        s=self.s["ready"]
        self.assertEqual(decide(self.c,s|dict(at=19)),"ready-at-query")
        self.assertEqual(decide(self.c,s|dict(at=20)),"stale-receipt")
        last=self.r|dict(sent=19,measured=20,seen=20)
        self.assertEqual(decide(self.c,s|dict(at=20,receipt=last)),"ready-at-query")
        self.assertEqual(decide(self.c,s|dict(at=21,receipt=last)),"expired-attempt")

    def test_new_arrival_cannot_repair_time(self):
        s=self.s["ready"]
        self.assertEqual(decide(self.c,s|dict(at=20,receipt=self.r|dict(seen=20))),"stale-receipt")
        self.assertEqual(decide(self.c,s|dict(receipt=self.r|dict(measured=14))),"reject-causality")
        self.assertEqual(decide(self.c,s|dict(receipt=self.r|dict(measured=True))),"reject-causality")
