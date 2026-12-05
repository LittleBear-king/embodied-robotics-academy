import json
import unittest
from itertools import combinations_with_replacement, product
from pathlib import Path

from model import project


class Matrix(unittest.TestCase):
    def test_fixed(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        outs = [project(r) for r in rows]
        self.assertEqual([o["cells"]["deadline"] for o in outs],
                         ["missing","missing","missing","straddles","mixed","within"])
        self.assertEqual(outs[0]["cells"],{"parser":"within","boot":"within","recovery":"missing","deadline":"missing"})
        self.assertEqual(outs[4]["bands"]["deadline"],["outside","within"])
        self.assertEqual(outs[5]["actual_board_validation"],"not-run")
        self.assertEqual(outs[1]["excluded"],[[0,["layer","fixture"]]])
        self.assertEqual(outs[3]["excluded"],[[1,["not-run"]]])

    def test_independent_possible_integer_oracle(self):
        required = [("parser","desktop","P1",1),("boot","model","M1",2),
                    ("recovery","board","B1",4),("deadline","board","D1",3)]
        checked = 0
        for (claim,L,F,t),layer,fixture,subject,state,(lo,hi) in product(
                required,("desktop","model","board"),("P1","M1","B1","D1"),
                ("A","B"),("observed","not-run"),list(combinations_with_replacement(range(6),2))):
            chosen = (L,F,"A","observed") == (layer,fixture,subject,state)
            values = {p in range(t+1) for p in range(lo,hi+1)}
            options = {frozenset({True}):"within",frozenset({False}):"outside",
                       frozenset({False,True}):"straddles"}
            r = project([[claim,layer,fixture,subject,state,lo,hi]])
            self.assertEqual(r["cells"][claim], options[frozenset(values)] if chosen else "missing")
            self.assertEqual(bool(r["excluded"]),not chosen)
            self.assertEqual(r["actual_board_validation"],"not-run")
            self.assertIs(r["permits_real_action"],False)
            checked += 1
        self.assertEqual(checked,4032)

    def test_no_substitution_or_vote(self):
        records = [["deadline","board","D1","A","observed",0,3],
                   ["deadline","board","D1","A","observed",4,4]]
        self.assertEqual(project(records),project(records[::-1]*3))
        self.assertEqual(project([records[0]])["cells"]["recovery"],"missing")

    def test_bad_rows(self):
        for row in (["other","model","M1","A","observed",0,1],
                    ["parser","desktop","P1","A","observed",True,1],
                    ["parser","desktop","P1","A","observed",3,2],
                    ["parser","desktop","P1","A","observed",0]):
            with self.subTest(row=row),self.assertRaises(ValueError):
                project([row])
