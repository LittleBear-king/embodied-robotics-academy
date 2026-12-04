import unittest
from compare import fixtures,audit,replay

class ContrastTest(unittest.TestCase):
    def test_audit(self):
        expected={
            "contrast":("model-difference",19,11,-8),
            "no_effect":("model-no-difference",8,8,0),
            "wrong_workload":("confounded",None,None,None),
            "wrong_context":("confounded",None,None,None),
            "wrong_capacity":("wrong-contrast",None,None,None),
            "missing_row":("incomplete",None,None,None),
            "same_total_bad_rows":("row-mismatch",None,None,None),
        }
        data=fixtures()
        self.assertEqual(set(data),set(expected))
        for name,case in data.items():
            with self.subTest(name=name):
                self.assertEqual(audit(case),expected[name])

    def test_cold_and_refetch_depend_on_history(self):
        self.assertEqual(replay(1,["A","B","A"]),[["cold",None,3],["cold","A",3],["refetch","B",5]])
        self.assertEqual(replay(1,["A"]),[["cold",None,3]])
