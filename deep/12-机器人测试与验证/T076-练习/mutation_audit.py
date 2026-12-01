"""Synthetic decision table and oracle sensitivity; never an external target."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest
import sys

@dataclass(frozen=True)
class Row:
    name: str
    value: Q
    generation: int
    expected: bool

CASES=(
    Row("nominal",Q(4),3,True),
    Row("inclusive edge",Q(5),3,True),
    Row("out of range",Q(51,10),3,False),
    Row("old recorded generation",Q(4),2,False),
    Row("overlap of both rejects",Q(51,10),2,False),
)

RULES={
    "reference":lambda v,g: v<=5 and g==3,
    "missing upper bound":lambda v,g: g==3,
    "missing generation":lambda v,g: v<=5,
    "wrong equality":lambda v,g: v<5 and g==3,
    "equivalent logical form":lambda v,g: not(v>5 or g!=3),
}

def matrix(cases):
    if not cases or any(not isinstance(r.value,Q) or type(r.generation) is not int for r in cases):
        raise ValueError("need exact numeric synthetic cases")
    if len({r.name for r in cases})!=len(cases):
        raise ValueError("duplicate case labels")
    return {name:tuple(row.name for row in cases if rule(row.value,row.generation)!=row.expected)
            for name,rule in RULES.items()}

class Checks(unittest.TestCase):
    def test_gold_table_known_independently(self):
        self.assertEqual(matrix(CASES)["reference"],())
        self.assertEqual(tuple(r.expected for r in CASES),(True,True,False,False,False))
    def test_nominal_not_sufficient(self):
        self.assertTrue(all(not mismatches for mismatches in matrix(CASES[:1]).values()))
    def test_individual_and_overlap_witnesses(self):
        table=matrix(CASES)
        self.assertEqual(table["missing upper bound"],("out of range",))
        self.assertEqual(table["missing generation"],("old recorded generation",))
        self.assertEqual(table["wrong equality"],("inclusive edge",))
        self.assertTrue(all(not value for value in matrix(CASES[-1:]).values()))
    def test_equivalence_in_synthetic_grid_not_global_proof(self):
        for n in range(-10,101):
            for gen in (-1,0,2,3,4):
                self.assertEqual(RULES["reference"](Q(n,10),gen),
                                 RULES["equivalent logical form"](Q(n,10),gen))
    def test_double_id_rejected(self):
        with self.assertRaises(ValueError): matrix((CASES[0],CASES[0]))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for group in (CASES[:1],CASES):
            for label,items in matrix(group).items(): print(label,items)
        print("synthetic QA only; no actual software or device behavior")
    else: sys.exit("use --test or no argument")
