from itertools import permutations
import json
from pathlib import Path
import unittest
from model import cases,verify,sha

class AuditTests(unittest.TestCase):
    def test_fixed(self):
        rows=list(cases())
        self.assertEqual(len(rows),8)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_order_and_only_one_matches(self):
        b=json.loads(Path(__file__).with_name("cases.json").read_text())["base"]
        layers=b["layers"]
        count=0
        for seq in permutations(layers):
            verdict=verify({**b,"layers":seq})
            self.assertEqual(isinstance(verdict,dict),[x["id"] for x in seq]==b["plan"])
            count+=isinstance(verdict,dict)
        self.assertEqual(count,1)

    def test_same_terminal_values_hide_an_intermediate_change(self):
        a=[["put","/paper/guide","stay"]]
        b=[["hide","/paper/guide",None]]
        c=[["put","/paper/guide","stay"]]
        def entry(i,p,o):
            return dict(id=i,parent=p,ops=o,sha=sha(o))
        final={"/paper/guide":["stay","C"]}
        full=verify(dict(plan=list("ABC"),layers=[entry("A","root",a),entry("B","A",b),
                                                  entry("C","B",c)],expected=final))
        short=verify(dict(plan=list("AC"),layers=[entry("A","root",a),entry("C","A",c)],
                          expected=final))
        self.assertEqual(full["final"],short["final"])
        self.assertIsNone(full["stages"][1]["diff"]["/paper/guide"][1])
        self.assertEqual(short["stages"][1]["diff"]["/paper/guide"][0],["stay","A"])
