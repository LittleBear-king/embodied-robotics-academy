from copy import deepcopy
from itertools import permutations, product
import json
from pathlib import Path
import unittest
from model import replay

FIX=json.loads(Path(__file__).with_name("cases.json").read_text())


def e(name,val,era=7,device="甲"):
    return [name,device,era,val]


class TestLifecycle(unittest.TestCase):
    def test_example_and_input(self):
        d=deepcopy(FIX)
        state,log=replay(**d)
        self.assertEqual([r[1] for r in log],["accepted","begin","closed","busy","identity",
            "finished","quiesce","release","unbind","probe","identity","publish","accepted"])
        self.assertEqual(state,("open",8,True,True,("青",)))
        self.assertEqual(d,FIX)

    def test_shutdown_does_not_prove_unbinding(self):
        events=[e("begin","shutdown"),e("quiesce",True),e("release",True),
                e("shutdown",True),e("probe",True,8)]
        state,log=replay("甲",7,events)
        self.assertEqual(state,("terminal",7,True,True,()))
        self.assertEqual([r[1] for r in log],["begin","quiesce","stage","shutdown","terminal"])

    def test_stage_witness_and_identity(self):
        start=[e("begin","detach"),e("quiesce",False),e("quiesce",True),
            e("release",False),e("release",True),e("unbind",True)]
        cont=[e("probe",True,9),e("probe",False,8),e("probe",True,8),
            e("submit","青",8),e("publish",False,8),e("publish",True,8)]
        state,log=replay("甲",7,start+cont)
        self.assertEqual([r[1] for r in log],["begin","unproved","quiesce","unproved","release",
            "unbind","identity","unproved","probe","closed","unproved","publish"])
        self.assertEqual(state,("open",8,True,True,()))

    def test_independent_linear_chain_oracle(self):
        core=("quiesce","release","unbind","probe","publish")
        steps=("blocked","quiet","released","unbound","prepared","open")
        checks=0
        for order,flags in product(permutations(core),product((False,True),repeat=5)):
            enabled=dict(zip(core,flags))
            rank={kind:i for i,kind in enumerate(order)}
            # Valid ordered prefix, recalculated on original positions.
            k=max(i for i in range(6) if all(enabled[x] for x in core[:i])
                  and sorted(core[:i],key=rank.get)==list(core[:i]))
            state,log=replay("甲",7,[e("begin","detach")]+[
                e(x,enabled[x],8 if x in ("probe","publish") else 7) for x in order])
            bound=k<3 or k>=4
            resource=k<2 or k>=4
            self.assertEqual(state,(steps[k],8 if k>=4 else 7,bound,resource,()))
            self.assertEqual([r[0] for r in log[1:] if r[0]==r[1]],list(core[:k]))
            checks+=1
        self.assertEqual(checks,3840)

    def test_ownership_and_duplicate(self):
        state,log=replay("甲",7,[e("submit","A"),e("submit","A"),
            e("finish","A",7,"乙"),e("finish","A"),e("submit","A")])
        self.assertEqual([r[1] for r in log],["accepted","duplicate","identity","finished","duplicate"])
        self.assertEqual(state,("open",7,True,True,()))

    def test_bad_input(self):
        for x in (["finish","甲",True,"A"],["begin","甲",7,"other"],
                  ["probe","甲",8,1],["release","甲"],["unknown","甲",7,True]):
            with self.assertRaises(ValueError):
                replay("甲",7,[x])


if __name__=="__main__":
    unittest.main()
