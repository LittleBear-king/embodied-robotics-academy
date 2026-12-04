from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import compare,replay

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class ScheduleAudit(unittest.TestCase):
    def test_hand_demo_and_unchanged(self):
        d=deepcopy(D)
        tag,base,cand=compare(**d)
        self.assertEqual(tag,"paired")
        self.assertEqual(base[1][1],(3,4,2,2))
        self.assertEqual(cand[1][1],(3,4,2,3))
        self.assertEqual(base[1][0]["乙"],(1,1,1,3,"late"))
        self.assertEqual(cand[1][0]["乙"],(1,0,1,2,"on-time"))
        self.assertEqual(cand[1][0]["甲"],(0,1,2,3,"on-time"))
        self.assertEqual(d,D)

    def test_frozen_and_coverage(self):
        d=deepcopy(D);d["candidate"]["contract"][0]="其他负载"
        self.assertEqual(compare(**d),("candidate-contract",None,None))
        d=deepcopy(D);d["candidate"]["coverage"]=None
        self.assertEqual(compare(**d),("candidate-coverage",None,None))
        d=deepcopy(D);d["candidate"]["ticks"].pop()
        self.assertEqual(compare(**d)[2],("coverage",None))

    def test_impossible_timing_and_idle(self):
        for ticks in (["乙","甲","甲","丙"],[None,"甲","乙","丙"],["甲","甲","甲","丙"]):
            self.assertEqual(replay(D["jobs"],ticks,4),("illegal",None))

    def test_short_window_is_not_fake_completion(self):
        tag,(rows,totals)=replay({"甲":[0,0,2,1]},["甲"],1)
        self.assertEqual(tag,"complete")
        self.assertEqual(rows["甲"],(0,0,1,None,"unfinished"))
        self.assertEqual(totals,(0,1,0,0))

    def test_independent_positions(self):
        n=0
        for ready_b,ticks in product(range(3),product((None,"甲","乙","丙"),repeat=5)):
            jobs={"甲":[0,0,2,3],"乙":[0,ready_b,1,2],"丙":[0,2,1,4]}
            slots={k:[i for i,x in enumerate(ticks) if x==k] for k in jobs}
            invalid=any(len(slots[k])>j[2] or any(t<j[1] for t in slots[k]) for k,j in jobs.items())
            invalid|=any(x is None and any(j[1]<=i and sum(t<i for t in slots[k])<j[2]
                                            for k,j in jobs.items()) for i,x in enumerate(ticks))
            if invalid:
                expected=("illegal",None)
            else:
                out={}
                for k,j in jobs.items():
                    sa=slots[k]
                    end=sa[-1]+1 if len(sa)==j[2] else None
                    waits=len(set(range(j[1],5 if end is None else end))-set(sa))
                    status="unfinished" if end is None else "on-time" if end<=j[3] else "late"
                    out[k]=(j[1]-j[0],waits,len(sa),end,status)
                expected=("complete",(out,(sum(v[3] is not None for v in out.values()),
                                          sum(v[2] for v in out.values()),sum(v[1] for v in out.values()),
                                          sum(v[4]=="on-time" for v in out.values()))))
            self.assertEqual(replay(jobs,list(ticks),5),expected)
            n+=1
        self.assertEqual(n,3072)

    def test_bad_shapes(self):
        with self.assertRaises(ValueError):
            replay(D["jobs"],[True,None,None,None],4)
        with self.assertRaises(ValueError):
            replay({"甲":[1,0,2,3]},["甲"],1)


if __name__=="__main__":
    unittest.main()
