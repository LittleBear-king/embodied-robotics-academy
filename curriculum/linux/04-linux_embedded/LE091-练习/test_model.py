import json
import unittest
from itertools import product
from pathlib import Path

from model import classify

EXPECTED = {
 (None,None):("A1","A2","B1"), (None,"base"):("A1","B1"), (None,"option"):("A2",),
 ("A",None):("A1","A2"), ("A","base"):("A1",), ("A","option"):("A2",),
 ("B",None):("B1",), ("B","base"):("B1",), ("B","option"):(),
}
# Enumerate supported plans constructively rather than reproducing upper-bound tests.
ALLOWED = {
 "A1":set(product(range(7),range(10),[0])) | set(product([0],range(10),range(4))),
 "A2":set(product(range(5),range(9),[0])),
 "B1":set(product([0],range(8),range(3))),
}


def card(rev, alt, demand):
    return {"id":"oracle", "revision":rev, "assembly":alt, "demand":list(demand)}


class Contract(unittest.TestCase):
    def test_frozen_batch(self):
        fixtures = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        results = [classify(row) for row in fixtures]
        self.assertEqual([r["classification"] for r in results], [
            "no-mapping","universal-paper","conditional","unsupported-all",
            "universal-paper","unsupported-all","universal-paper"])
        self.assertEqual(results[2]["rows"]["A2"], ["limit:vision"])
        self.assertEqual(results[3]["rows"]["A1"], ["mutex:vision+debug"])
        self.assertEqual(results[2]["eligible"], ["A1"])
        self.assertIsNone(results[0]["marginal_minima"])
        self.assertEqual(results[1]["marginal_minima"], (0,7,0))
        self.assertFalse(any(r["permits_real_action"] for r in results))

    def test_independent_set_domains(self):
        checked = 0
        for (rev,alt), possible in EXPECTED.items():
            for triple in product(range(8),range(11),range(5)):
                paper = classify(card(rev,alt,triple))
                valid = tuple(i for i in possible if triple in ALLOWED[i])
                self.assertEqual(tuple(paper["rows"]), possible)
                self.assertEqual(tuple(paper["eligible"]), valid)
                if not possible:
                    expected = "no-mapping"
                else:
                    expected = {0:"unsupported-all", len(possible):"universal-paper"}.get(len(valid),"conditional")
                self.assertEqual(paper["classification"], expected)
                self.assertIs(paper["permits_real_action"], False)
                checked += 1
        self.assertEqual(checked,3960)
        self.assertEqual(tuple(len(ALLOWED[i]) for i in ("A1","A2","B1")),(100,45,24))

    def test_marginal_not_joint(self):
        r = classify(card("A","base",(6,9,3)))
        self.assertEqual(r["marginal_minima"], (6,9,3))
        self.assertEqual(r["classification"],"unsupported-all")
        self.assertEqual(r["rows"], {"A1":["mutex:vision+debug"]})

    def test_schema(self):
        valid = card(None,None,(0,0,0))
        for edits in ({"revision":""},{"revision":"C"},{"assembly":"latest"},{"demand":[0,True,0]},
                      {"demand":[0,-1,0]},{"demand":[0,0]},{"id":""},{"extra":0}):
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                classify({**valid, **edits})
