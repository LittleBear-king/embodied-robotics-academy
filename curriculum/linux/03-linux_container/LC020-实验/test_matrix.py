import unittest
from matrix import audit,fixture

class MatrixTests(unittest.TestCase):
    def test_cases(self):
        expected={
            "complete":("matrix-verified",()),"reordered":("matrix-verified",()),
            "wrong_window":("wrong-envelope",()),
            "missing":("matrix-not-verified",(("time","missing-row"),)),
            "duplicate":("matrix-not-verified",(("process","duplicate-row"),)),
            "wrong_subject":("matrix-not-verified",(("ipc","wrong-subject"),)),
            "wrong_baseline":("matrix-not-verified",(("user","wrong-baseline"),)),
            "two_changes":("matrix-not-verified",(("network","uncontrolled"),)),
            "no_change":("matrix-not-verified",(("mount","uncontrolled"),)),
            "label_instead_of_evidence":("matrix-not-verified",(("process","record-mismatch"),)),
            "unexpected":("unexpected-row",()),
        }
        data=fixture()
        self.assertEqual(set(data["cases"]),set(expected))
        for name,case in data["cases"].items():
            with self.subTest(name=name):
                status,rows=audit(data["spec"],case)
                self.assertEqual((status,tuple(r for r in rows if r[1]!="checked")),expected[name])
                self.assertEqual(len(rows),0 if name=="wrong_window" else 6)

    def test_simultaneous_failures_remain_visible(self):
        data=fixture()
        case=data["cases"]["two_changes"]
        case["rows"].pop()
        _,rows=audit(data["spec"],case)
        states=dict(rows)
        self.assertEqual(states["network"],"uncontrolled")
        self.assertEqual(states["time"],"missing-row")
        self.assertEqual(states["mount"],"checked")
