from dataclasses import replace
from itertools import product
import unittest
from coverage_model import Record, audit

def record(name, point, expected, bounds):
    return Record(name,"paper-plan",point,"paper-ref-A" if point == "entry" else "paper-ref-B",
                  expected,bounds)

class Review(unittest.TestCase):
    def test_named_records(self):
        group = (record("a","entry","low",(0,1)), record("b","entry","low",(1,1)),
                 record("c","end","high",(2,3)), record("d","entry","high",(1,2)),
                 record("e","end","low",(2,2)))
        self.assertEqual(audit(group), (
            (("a","accepted"),("b","accepted"),("c","accepted"),("d","ambiguous"),("e","wrong_band")),
            ((("entry","low"),2),(("end","high"),1)), (("entry","high"),("end","low"))))
        self.assertEqual(audit(group[::-1]),audit(group))

    def test_independent_digit_worlds(self):
        bounds = [None] + [(x,y) for x in range(4) for y in range(x,4)]
        options = tuple(product(("entry","end"),("low","high"),bounds))
        totals = [0,0,0]
        for attrs1,attrs2 in product(options,repeat=2):
            pair = (record("one",*attrs1),record("two",*attrs2))
            expected_covered = []
            grades = []
            for item in pair:
                if item.bounds is None:
                    label = "missing"
                else:
                    digits = {i for i in range(4) if item.bounds[0] <= i <= item.bounds[1]}
                    truth = {i in ({0,1} if item.expected == "low" else {2,3}) for i in digits}
                    label = {frozenset((True,)):"accepted",frozenset((False,)):"wrong_band",
                             frozenset((True,False)):"ambiguous"}[frozenset(truth)]
                    if label == "accepted":
                        expected_covered.append((item.point,item.expected))
                grades.append((item.name,label))
            actual = audit(pair)
            self.assertEqual(actual[0],tuple(grades))
            self.assertEqual(dict(actual[1]),{cell:expected_covered.count(cell) for cell in expected_covered})
            self.assertEqual(set(actual[2]),set(product(("entry","end"),("low","high")))-set(expected_covered))
            totals[len(actual[1])] += 1
        self.assertEqual(totals,[1024,804,108])

    def test_repeats_not_coverage(self):
        r = record("a","end","low",(0,0))
        self.assertEqual(audit((r,replace(r,name="b")))[1],((("end","low"),2),))
        self.assertEqual(audit((replace(r,bounds=None),))[0],(("a","missing"),))

    def test_input_contract(self):
        r = record("a","end","low",(0,0))
        for bad in ([r], (r,r), (replace(r,reference="paper-ref-A"),),
                    (replace(r,plan="other"),), (replace(r,bounds=(False,1)),),
                    (replace(r,bounds=(3,2)),), (replace(r,expected="nominal"),)):
            with self.assertRaises(ValueError):
                audit(bad)

if __name__ == "__main__":
    unittest.main()
