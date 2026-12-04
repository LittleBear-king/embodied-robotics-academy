import itertools
import unittest
from model import load, observe, replay


class AffinityTests(unittest.TestCase):
    def test_modes(self):
        d=load()
        for patch, last in zip(d["modes"].values(), [(4,"fits",[1,2]),(4,"outside",[1])]):
            rows=d["base"][:-1]+[dict(d["base"][-1],**patch)]
            self.assertEqual(replay(d["scope"],rows),("timeline",[(0,"fits",[1,2]),(2,"fits",[1,2]),last]))

    def test_membership_oracle(self):
        d=load()
        row=d["base"][0]
        for p,g,o,cpu in itertools.product(range(16),range(16),range(16),(None,0,1,2,3)):
            inputs=[[x for x in range(4) if bits & (1 << x)] for bits in (p,g,o)]
            wanted=[x for x in range(4) if ((p & g & o) >> x) & 1]
            if cpu is None:
                code="no-run-evidence" if wanted else "empty"
            else:
                code="fits" if cpu in wanted else "outside"
            self.assertEqual(observe(d["scope"],dict(row,request=inputs[0],group=inputs[1],online=inputs[2],where=cpu)),(code,wanted))

    def test_scope_unknowns_and_order(self):
        d=load()
        c,row=d["scope"],d["base"][0]
        for patch,want in [
            ({"round":3},("wrong-scope",None)),
            ({"group":None},("unknown-mask",None)),
            ({"online":[],"where":None},("empty",[])),
            ({"where":None},("no-run-evidence",[1,2])),
            ({"request":[9]},("bad-domain",None)),
            ({"where":9},("bad-domain",None)),
        ]:
            self.assertEqual(observe(c,dict(row,**patch)),want)
        self.assertEqual(replay(c,[row,row]),("time-order",[]))
