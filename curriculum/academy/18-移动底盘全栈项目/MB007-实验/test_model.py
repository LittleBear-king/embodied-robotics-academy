import json
import unittest
from itertools import combinations_with_replacement,product
from pathlib import Path

from model import compare

TRIALS = (("delivery","goal","receipt",range(292,309),set(range(295,306))),
          ("yield","entries","reservation",range(5),{0}),
          ("revoke","old_activity","closed",range(5),{0}))


class Cards(unittest.TestCase):
    def test_fixed(self):
        cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        r = [compare(c) for c in cases]
        self.assertEqual([x["verdict"] for x in r],[
            "paper-supported","paper-pending","paper-pending","paper-rejected",
            "paper-supported","paper-pending","paper-pending","paper-rejected","paper-supported",
            "paper-pending","paper-pending"])
        self.assertEqual(r[9]["excluded"],[[1,["other-task","other-window"]]])
        self.assertEqual(r[10]["conditions"]["entries"],"mixed")
        self.assertTrue(all(x["actual_test"]=="not-run" and x["permits_real_action"] is False for x in r))

    def test_independent_interval_and_scope(self):
        n = 0
        for kind,a,b,domain,allowed in TRIALS:
            for (lo,hi),flag,scope_numeric,scope_flag in product(
                    combinations_with_replacement(domain,2),("yes","no","unknown"),
                    (("T","W"),("T","V"),("U","W"),("U","V")),
                    (("T","W"),("T","V"),("U","W"),("U","V"))):
                possible = {x in allowed for x in range(lo,hi+1)}
                levels = {frozenset({True}):"supports",frozenset({False}):"refutes",
                          frozenset({True,False}):"uncertain"}
                expect = {a:levels[frozenset(possible)] if scope_numeric==("T","W") else "missing",
                          b:{"yes":"supports","no":"refutes","unknown":"uncertain"}[flag]
                          if scope_flag==("T","W") else "missing"}
                precedence = {"supports":0,"missing":1,"uncertain":1,"refutes":2}
                aggregate = ("paper-supported","paper-pending","paper-rejected")[
                    max(precedence[t] for t in expect.values())]
                r = compare({"kind":kind,"cards":[[*scope_numeric,a,[lo,hi]],[*scope_flag,b,flag]]})
                self.assertEqual(r["conditions"],expect)
                self.assertEqual(r["verdict"],aggregate)
                self.assertEqual(r["actual_test"],"not-run")
                self.assertIs(r["permits_real_action"],False)
                n += 1
        self.assertEqual(n,8784)

    def test_no_cross_scenario_and_duplicates(self):
        cases = [["T","W","closed","yes"],["T","W","old_activity",[0,0]]]
        self.assertEqual(compare({"kind":"revoke","cards":cases}),compare({"kind":"revoke","cards":cases[::-1]*2}))
        with self.assertRaises(ValueError):
            compare({"kind":"delivery","cards":cases})

    def test_bad_inputs(self):
        for val in ([306,295],[True,309],[295.0,309],[],[-1,309],[0,401]):
            with self.subTest(val=val),self.assertRaises(ValueError):
                compare({"kind":"delivery","cards":[["T","W","goal",val]]})
