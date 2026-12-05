from itertools import permutations,product
from pathlib import Path
import json
import unittest

from model import verify

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())
SPEC=DATA["spec"]
NOMINAL=SPEC["nominal"]


class Paper(unittest.TestCase):
    def test_cases(self):
        r={x["id"]:verify(SPEC,x) for x in DATA["cards"]}
        self.assertEqual(r["nominal"]["state"],"paper match")
        self.assertEqual(r["double_swap"]["state"],"mismatch")
        self.assertEqual(r["double_swap"]["end_to_end"],r["nominal"]["end_to_end"])
        self.assertEqual(r["double_swap"]["differences"],["chA","chB","wL","wR"])
        self.assertEqual(r["rotation"]["differences"],["sX","sY"])
        self.assertEqual(r["up_only"]["state"],"incomplete")
        self.assertEqual(r["up_only"]["axes"],dict(all=8,proper=4))
        self.assertIsNone(r["wrong_fixture"]["axes"])
        self.assertEqual(r["mixed_missing"]["state"],"mismatch")

    def test_model_worlds(self):
        axes=[x for x in product(("+x","-x","+y","-y","+z","-z"),repeat=3)
              if len({v[1:] for v in x})==3]
        self.assertEqual(len(axes),48)
        n=0
        for wheels,channel,signs,pose in product(permutations("XY"),permutations("LR"),
                                                 product((1,-1),repeat=2),axes):
            obs=dict(zip(NOMINAL,(*wheels,*channel,*signs,*pose)))
            nominal_world=NOMINAL.items()<=obs.items()
            for view in (obs,{k:v for k,v in obs.items() if k!="sX"},
                         {k:v for k,v in obs.items() if k in ("sZ","wL")}):
                outcome=verify(SPEC,dict(unit="U",fixture="F",evidence=view))
                can_match=view.items()<=NOMINAL.items()
                expected=("paper match" if nominal_world and len(view)==len(NOMINAL) else
                          "incomplete" if can_match else "mismatch")
                self.assertEqual(outcome["state"],expected)
                n+=1
        self.assertEqual(n,2304)

    def test_handness(self):
        mirror=dict(NOMINAL,sZ="-z")
        r=verify(SPEC,dict(unit="U",fixture="F",evidence=mirror))
        self.assertEqual(r["axes"],dict(all=1,proper=0))
        self.assertEqual(r["state"],"mismatch")
