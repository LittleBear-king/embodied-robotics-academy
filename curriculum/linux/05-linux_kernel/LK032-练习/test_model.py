import itertools
import unittest
from model import inspect, load


class InheritanceTests(unittest.TestCase):
    def test_fixed(self):
        d=load()
        for flag,nice in [(False,-3),(True,0)]:
            kind,res=inspect(dict(d["parent"],reset_on_fork=flag),d["fork"],d["first"])
            self.assertEqual((kind,res["child"]["nice"],res["child"]["spent"],res["child_ready_interval"]),("known",nice,0,[4,7]))
            self.assertEqual(res["parent_spent_at_snapshot"],19)

    def test_matrix(self):
        d=load()
        policy_truth = {"NORMAL": ("NORMAL","NORMAL"),"FIFO": ("FIFO","NORMAL"),"RR": ("RR","NORMAL")}
        for policy, (value, reset_value), flag, affinity, p_first, c_first in itertools.product(
            policy_truth, ((-3,0),(0,0),(5,5)), (False,True), ([0],[0,2]), range(4,8), range(4,8)
        ):
            parent = dict(d["parent"],policy=policy,nice=value,reset_on_fork=flag,affinity=affinity)
            first = {"parent":p_first,"child":c_first}
            status, res=inspect(parent,4,first)
            expected={"policy":policy_truth[policy][flag],"nice":(value,reset_value)[flag],
                      "affinity":affinity,"spent":0,"reset_on_fork":False}
            self.assertEqual((status,res["child"],res["first"],res["child_ready_interval"]),("known",expected,first,[4,c_first]))

    def test_evidence_and_isolation(self):
        d=load()
        for parent,first,want in [
            (dict(d["parent"],round=3),d["first"],"scope"),
            (d["parent"],{"parent":5},"missing"),
            (d["parent"],{"parent":5,"child":3},"time"),
            (dict(d["parent"],affinity=[]),d["first"],"unsupported"),
            (dict(d["parent"],policy="other"),d["first"],"unsupported"),
        ]:
            self.assertEqual(inspect(parent,4,first),(want,None))
        parent=d["parent"]
        res=inspect(parent,4,d["first"])[1]
        res["child"]["affinity"].append(9)
        self.assertEqual(parent["affinity"],[0,2])
