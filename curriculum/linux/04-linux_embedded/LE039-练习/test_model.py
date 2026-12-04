from itertools import product
import json
from pathlib import Path
import unittest

from model import combine, evaluate, inspect_symbol

DATA = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))


def case(name):
    r = next(c for c in DATA["cases"] if c["name"] == name)
    return evaluate(*[{**DATA[k],**r.get(k,{})} for k in ("target","module","inventory")])


class Manifest(unittest.TestCase):
    def test_independent_mismatch_dimensions(self):
        self.assertEqual(case("match")["decision"],"accept")
        self.assertEqual(case("stamp-mismatch")["gates"]["stamp"],"fail")
        self.assertEqual(case("crc-mismatch")["symbols"]["paper_aux"]["version"],"fail")
        self.assertEqual(case("late-provider")["symbols"]["paper_aux"]["stage"],"fail")
        self.assertEqual(case("late-provider")["symbols"]["paper_aux"]["version"],"pass")

    def test_missing_is_not_incompatible_without_cover(self):
        self.assertEqual(case("missing-complete")["decision"],"reject")
        self.assertEqual(case("missing-partial")["decision"],"hold")
        self.assertEqual(case("missing-request-crc")["symbols"]["paper_aux"]["version"],"unknown")

    def test_mode_and_material(self):
        self.assertEqual(case("mode-not-applicable")["symbols"]["paper_aux"]["version"],"na")
        self.assertEqual(case("mode-unknown")["decision"],"hold")
        foreign = case("wrong-inventory")
        self.assertEqual((foreign["decision"],foreign["symbols"]),("hold",{}))
        self.assertEqual(case("wrong-issued-cohort")["decision"],"reject")

    def test_duplicate_provider_not_selected(self):
        entries = DATA["inventory"]["exports"]
        impostor = ["paper_aux","another","token-B","ready"]
        with self.assertRaises(ValueError):
            evaluate(DATA["target"],DATA["module"],{**DATA["inventory"],"exports":[*entries,impostor]})

    def test_independent_symbol_table(self):
        token_table = {(None,None):"unknown",(None,"p"):"unknown",(None,"q"):"unknown",
                       ("p",None):"unknown",("p","p"):"pass",("p","q"):"fail"}
        availability = {"ready":"pass","late":"fail","unknown":"unknown"}
        count = 0
        for mode, full, present, wanted, offered, stage in product(
                (False,True),(False,True),(False,True),(None,"p"),(None,"p","q"),availability):
            export = ("provider",offered,stage) if present else None
            out = inspect_symbol(mode,full,wanted,export)
            expected = dict(export="pass" if present else "fail" if full else "unknown",
                            version=token_table[wanted,offered] if mode and present else "unknown" if mode else "na",
                            stage=availability[stage] if present else "unknown",
                            supplier="provider" if present else None)
            self.assertEqual(out,expected)
            count += 1
        self.assertEqual(count,144)

    def test_independent_rollup(self):
        counts = {"accept":0,"hold":0,"reject":0}
        for row in product(("pass","unknown","fail"),repeat=4):
            ref = "reject" if any(x == "fail" for x in row) else (
                  "accept" if all(x == "pass" for x in row) else "hold")
            actual = combine(row)
            self.assertEqual(actual,ref)
            counts[actual] += 1
        self.assertEqual(counts,dict(accept=1,hold=15,reject=65))


if __name__ == "__main__":
    unittest.main()
