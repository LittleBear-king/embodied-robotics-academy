from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import replay

FIX=json.loads(Path(__file__).with_name("cases.json").read_text())


class LedgerTest(unittest.TestCase):
    def test_manual_rows(self):
        d=deepcopy(FIX)
        state,ledger,rows=replay(**d)
        self.assertEqual((state,ledger),("suspended",()))
        self.assertEqual([r[1] for r in rows],["debt","no-work-permit","put",
            "no-ticket","absent","acquired","started","in-flight","finished","put",
            "delay","child","callback","suspended"])
        self.assertEqual(FIX,d)

    def test_same_count_unlike_state(self):
        values=[]
        for start,action,outcome in (("active","resume-get",True),("suspended","get-sync",False)):
            s,t,r=replay(start,3,0,[[1,action,"甲",outcome]])
            values.append((r[-1][3],s,t))
        self.assertEqual(values,[(1,"active",(("甲","usable"),)),(1,"suspended",(("甲","debt"),))])

    def test_independent_release_identity(self):
        d=[[1,"resume-get","A",True],[1,"resume-get","B",True],
           [1,"start","B"],[2,"put","A"],[2,"put","A"],[3,"auto",0,True,True],
           [3,"resume-get","A",True],[4,"finish","B"],[4,"put","B"]]
        state,tickets,rows=replay("active",0,0,d)
        self.assertEqual([row[3] for row in rows],[1,2,2,1,1,1,1,1,0])
        self.assertEqual([rows[i][1] for i in (4,5,6)],["absent","held","reused-id"])
        self.assertEqual((state,tickets),("active",()))

    def test_independent_reference(self):
        checks=0
        for initial,style,ok,remove,child,policy,cb,dt,delay in product(
                ("active","suspended"),("get-sync","resume-get"),(False,True),
                (False,True),range(2),(False,True),(False,True),range(4),range(4)):
            events=[[0,style,"甲",ok]]
            if remove:
                events.append([0,"put","甲"])
            events.append([dt,"auto",child,policy,cb])
            state,ledger,rows=replay(initial,delay,0,events)
            votes={0 if ok or style=="get-sync" else 1}
            held=0 in votes and not remove
            awake=initial=="active" or ok
            tests={0:("already-suspended",awake),1:("held",not held),2:("child",child==0),
                   3:("policy",policy),4:("delay",dt>=delay),5:("callback",cb)}
            failed={i for i,(_,verdict) in tests.items() if not verdict}
            self.assertEqual(rows[-1][1],tests[min(failed)][0] if failed else "suspended")
            self.assertEqual(state,"active" if awake and failed else "suspended")
            self.assertEqual(len(ledger),int(held))
            checks+=1
        self.assertEqual(checks,2048)

    def test_same_tick_constraints(self):
        d=[[1,"resume-get","甲",True],[1,"get-sync","乙",False],[1,"start","甲"],
           [2,"finish","乙"],[2,"finish","甲"],[2,"put","甲"],[2,"put","乙"]]
        waiting=[2,"auto",0,True,True]
        self.assertEqual(replay("active",0,0,d+[waiting])[0],"suspended")
        self.assertEqual(replay("active",0,0,d[:-1]+[waiting,d[-1]])[0],"active")

    def test_bad_input(self):
        for events in ([[1,"auto",True,True,True]],[[1,"get-sync","甲",0]],
                       [[2,"auto",0,True,True],[1,"put","甲"]],[[0,"unknown"]]):
            with self.assertRaises(ValueError):
                replay("active",0,0,events)


if __name__=="__main__":
    unittest.main()
