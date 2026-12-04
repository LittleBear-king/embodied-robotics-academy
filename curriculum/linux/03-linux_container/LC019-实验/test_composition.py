import unittest
from composition import LAYERS,audit,fixtures

class CompositionTest(unittest.TestCase):
    def test_audit(self):
        data=fixtures()
        expected={
            "baseline":None, "reordered":None,
            "same_names_not_proof":("process","contradicted"),
            "mapped_not_access":("user","contradicted"),
            "mount_contradiction":("mount","contradicted"),
            "foreign_ipc":("ipc","missing"),
            "wrong_net_scope":("network","wrong-scope"),
            "clock_missing":("clock","missing"),
            "wrong_window":("clock","missing"),
            "wrong_layout":("clock","missing"),
            "repeated":("mount","ambiguous")
        }
        self.assertEqual(set(expected),set(data["cases"]))
        for name,problem in expected.items():
            with self.subTest(name=name):
                overall,notes=audit(data["plan"],data["cases"][name])
                self.assertEqual(tuple(x[0] for x in notes),LAYERS)
                self.assertEqual(tuple(x for x in notes if x[1]!="confirmed"),(problem,) if problem else ())
                self.assertEqual(overall,"model-contract-not-met" if problem else "model-contract-met")

    def test_same_scope_extra_row_is_not_silent_deduplication(self):
        data=fixtures()
        rows=data["cases"]["baseline"]
        row=rows[3]
        self.assertEqual(dict(audit(data["plan"],rows+[row])[1])["ipc"],"ambiguous")
        self.assertEqual(audit(data["plan"],rows+[["other-run",*row[1:]]]),audit(data["plan"],rows))
