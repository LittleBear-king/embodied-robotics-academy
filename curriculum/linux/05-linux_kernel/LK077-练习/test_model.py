from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import simulate

DEMO=json.loads(Path(__file__).with_name("cases.json").read_text())
LABELS=["entry","ordinary-child","ordinary-parent","late-child","late-parent","noirq-child","noirq-parent"]


class CourseTest(unittest.TestCase):
    def test_full_round_trip(self):
        d=deepcopy(DEMO)
        self.assertEqual(simulate(**d),("wake-after",True,LABELS,LABELS[::-1],[],True))
        self.assertEqual(d,DEMO)

    def test_commit_adjacent_wakes(self):
        for pos,entered in ((6,False),(7,True)):
            d=dict(DEMO,wake={"attempt":7,"boundary":pos})
            reason,actual,hist,undo,tail,open_=simulate(**d)
            self.assertEqual((reason,actual),("wake-after" if entered else "cancel",entered))
            self.assertEqual(hist,LABELS)
            self.assertEqual(undo,LABELS[::-1])
            self.assertEqual((tail,open_),([],True))

    def test_no_handoff_to_bad_parent(self):
        d=dict(DEMO,restore_failure="noirq-parent")
        reason,entered,hist,undo,tail,open_=simulate(**d)
        self.assertEqual((reason,entered,hist,undo,tail,open_),
                         ("wake-after",True,LABELS,[],LABELS,False))
        d=dict(DEMO,restore_failure="late-parent")
        self.assertEqual(simulate(**d)[3:],
                         (["noirq-parent","noirq-child"],LABELS[:5],False))

    def test_early_prerequisites(self):
        self.assertEqual(simulate(**dict(DEMO,prepared=False)),
                         ("prepare-block",False,[],[],[],True))
        self.assertEqual(simulate(**dict(DEMO,drained=False)),
                         ("drain-block",False,["entry"],["entry"],[],True))
        d=dict(DEMO,drained=False,restore_failure="entry")
        self.assertEqual(simulate(**d),("drain-block",False,["entry"],[],["entry"],False))

    def test_independent_position_rank(self):
        checks=0
        for bits,pos,era,stop in product(range(64),range(8),(6,7),range(8)):
            v=[bool(bits & (1<<i)) for i in range(6)]
            ranked={(j,1):"blocked-"+LABELS[j+1] for j,success in enumerate(v) if not success}
            if era==7 and pos<7:
                ranked[(pos,0)]="cancel"
            key=min(ranked,default=(6,2))
            entering=key==(6,2)
            cause=ranked.get(key,"wake-after" if era==7 and pos==7 else "sleep")
            committed=LABELS[:key[0]+1]
            lock=LABELS[stop] if stop<7 else None
            cut=(committed.index(lock)+1) if lock in committed else 0
            if cause=="sleep":
                cut=len(committed)
            released=committed[cut:][::-1]
            expected=(cause,entering,committed,released,committed[:cut],cut==0)
            d=dict(DEMO,callbacks=v,wake={"attempt":era,"boundary":pos},restore_failure=lock)
            self.assertEqual(simulate(**d),expected)
            checks+=1
        self.assertEqual(checks,8192)

    def test_paper_shapes(self):
        for field,value in (("attempt",True),("prepared",1),("drained",0),
                            ("callbacks",[1]*6),("wake",{"attempt":7,"boundary":8}),
                            ("restore_failure","other")):
            with self.assertRaises(ValueError):
                simulate(**dict(DEMO,**{field:value}))


if __name__=="__main__":
    unittest.main()
