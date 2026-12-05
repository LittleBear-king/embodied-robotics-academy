import json
from fractions import Fraction
from itertools import product
from pathlib import Path
import unittest
from model import interval,report


def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class Tests(unittest.TestCase):
    def test_interval_by_enumeration(self):
        seq = (None,0,1)
        for flat in product(seq,repeat=6):
            expected = set()
            for values in product(*[(0,1) if x is None else (x,) for x in flat]):
                expected.add(Fraction(sum(values[1::2])-sum(values[::2]),3))
            actual,_,_ = interval(tuple(zip(flat[::2],flat[1::2])))
            self.assertEqual(actual,(min(expected),max(expected)),flat)

    def test_paper_expected_and_perturbations(self):
        d = fixture()
        source = report(d)
        self.assertEqual(source["overall"],{"equal":["-1/12","1/12"],"wide":["1/12","1/6"]})
        self.assertEqual(source["groups"]["narrow/heavy"]["bounds"],["-1/3","1/3"])
        self.assertEqual(source["groups"]["narrow/heavy"]["complete_only"],"-1")
        self.assertEqual(source["groups"]["narrow/light"]["reference"]["failed_other"],1)
        self.assertEqual(sum(r["complete"] for r in source["groups"].values()),10)
        self.assertEqual(source["excluded_sides"],[["NH2","candidate","wrong_map"],["NH3","reference","unknown"]])
        d["blocks"][-2][4][1] = "no_path"
        self.assertEqual(report(d),source)
        d["blocks"][-2][4][0] = "narrow-frozen-v1"
        self.assertEqual(report(d)["overall"]["equal"],["-1/12","0"])
        d["blocks"][-2][4][1] = "success"
        self.assertEqual(report(d)["overall"]["equal"],["0","1/12"])
        d = fixture()
        for row in d["blocks"]:
            row[3],row[4] = row[4],row[3]
        self.assertEqual(report(d)["overall"]["wide"],["-1/6","-1/12"])

    def test_invalid_design(self):
        d = fixture()
        d["blocks"].append(d["blocks"][0])
        with self.assertRaisesRegex(ValueError,"identity"):
            report(d)
        d = fixture()
        d["weights"]["equal"] = ["1","-1","0","1"]
        with self.assertRaisesRegex(ValueError,"weight"):
            report(d)
        d = fixture()
        d["blocks"] = d["blocks"][:-3]
        with self.assertRaisesRegex(ValueError,"empty"):
            report(d)
