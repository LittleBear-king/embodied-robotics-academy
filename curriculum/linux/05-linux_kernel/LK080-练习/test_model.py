from copy import deepcopy
from itertools import permutations,product
import json
from pathlib import Path
import unittest
from model import paper_events,replay

CARD=json.loads(Path(__file__).with_name("cases.json").read_text())
K=CARD["key"]
ROUTES=dict(CARD["permutations"])
D=paper_events(K,ROUTES["complete"])


class EvidenceTest(unittest.TestCase):
    def test_hand_cases(self):
        d=deepcopy(D)
        self.assertEqual(replay(K,d)[0],("detached",False,False,False))
        self.assertEqual(D,d)
        state,log=replay(K,paper_events(K,ROUTES["unmap-before-quiet"]))
        self.assertEqual(state,("quiet",True,True,False))
        self.assertEqual([r[1] for r in log].count("order"),2)
        self.assertEqual(sorted(x[0] for x in log),sorted(x[0] for x in D))
        state,log=replay(K,paper_events(K,ROUTES["wrong-package-same-name"]))
        self.assertEqual(state,("mapped",True,True,False))
        self.assertEqual([r[1] for r in log][-2:],["identity","order"])

    def test_wrong_identity_fields(self):
        for col,value in enumerate(("乙",8,10,"橙")):
            wrong=K.copy(); wrong[col]=value
            for i,(g,s,k,p) in enumerate(D):
                state,log=replay(K,D[:i]+[(g,s,wrong,p)])
                self.assertEqual(log[-1][1],"identity")
                self.assertEqual(state,replay(K,D[:i])[0])

    def test_failed_first_evidence(self):
        g,s,k,_=D[1]
        state,log=replay(K,[D[0],(g,s,k,False),D[2],D[1],D[2]])
        self.assertEqual([r[1] for r in log],["pass","unproved","order","pass","pass"])
        self.assertEqual(state,("mapped",True,True,False))

    def test_wrong_source(self):
        for i,(g,s,k,p) in enumerate(D):
            state,log=replay(K,D[:i]+[(g,"unknown",k,p)]+D[i+1:])
            self.assertEqual(log[i][1],"source")
            self.assertEqual(state,replay(K,D[:i])[0])

    def test_independent_longest_prefix(self):
        phases=("verified","open","closed","quiet","unmapped","detached")
        checks=0
        for perm,flags in product(permutations(range(5)),product((False,True),repeat=5)):
            coord={kind:i for i,kind in enumerate(perm)}
            k=max(n for n in range(6) if all(flags[:n])
                  and sorted(range(n),key=coord.get)==list(range(n)))
            events=D[:4]+[(*D[i+4][:3],flags[i]) for i in perm]
            end,steps=replay(K,events)
            self.assertEqual(end,(phases[k],k<4,k<5,k==1))
            self.assertEqual(sum(r[1]=="pass" for r in steps),4+k)
            checks+=1
        self.assertEqual(checks,3840)

    def test_bad_witness_shape(self):
        for row in (["bind","bus",K,1],["open","bus",K,True],
                    ["bind","bus",["甲",True,9,"蓝"],True],["bind","bus",K]):
            with self.assertRaises(ValueError):
                replay(K,[row])


if __name__=="__main__":
    unittest.main()
