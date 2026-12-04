import unittest
from delay import fixtures, summarize, union_length

class DelayTest(unittest.TestCase):
    def test_cases(self):
        expected = {
            "overlap":("bounded",60,35,25,0,0),
            "parallel":("bounded",60,4,56,5,0),
            "missing_end":("partial",60,10,50,0,1),
            "unknown_capture":("partial",60,0,60,0,0),
            "clean_zero":("bounded",60,0,60,0,0),
            "missing_request_end":("invalid-request-window",None,None,None,0,0),
            "outside_and_reversed":("partial",60,0,60,0,1),
        }
        data=fixtures()
        self.assertEqual(set(data),set(expected))
        for name,case in data.items():
            with self.subTest(name=name):
                self.assertEqual(summarize(case),expected[name])

    def test_union_against_enumerated_units(self):
        spans=[(a,b) for a in range(6) for b in range(a,7)]
        for left in spans:
            for right in spans:
                units=set(range(*left)) | set(range(*right))
                self.assertEqual(union_length([left,right]),len(units))
