"""Fictional bounded claims, not an evaluation or release of real machinery."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Evidence:
    name:str
    role:str
    revision:str
    case:str
    interval:tuple

BASE=(Evidence("demand","load","candidate-a","dry-flat",(Q(2),Q(3))),
      Evidence("support","capacity","candidate-a","dry-flat",(Q(4),Q(5))),
      Evidence("gap","clearance","candidate-a","dry-flat",(Q(1),Q(2))))
MIN=Q(1,2)

def review(records, revision, model_case):
    names=set()
    rows={}
    unrelated=[]
    for x in records:
        if x.name in names: raise ValueError("duplicate witness")
        names.add(x.name)
        if x.revision!=revision or x.case!=model_case:
            unrelated.append(x.name); continue
        if x.role in rows or x.role not in ("load","capacity","clearance"):
            raise ValueError("ambiguous toy witness role")
        lo,hi=x.interval
        if lo>hi: raise ValueError("unordered toy interval")
        rows[x.role]=(lo,hi)
    def need(role): return rows.get(role)
    d,c,g=need("load"),need("capacity"),need("clearance")
    if d is None or c is None: material="missing bound"
    elif d[1]<=c[0]: material="bounded paper load fits"
    elif d[0]>c[1]: material="definite paper load excess"
    else: material="load interval unresolved"
    if g is None: area="missing gap"
    elif g[0]>=MIN: area="bounded paper gap fits"
    elif g[1]<MIN: area="definite paper gap conflict"
    else: area="gap interval unresolved"
    return {"structure":material,"geometry":area,"ignored":sorted(unrelated),"real_release":False}

class Tests(unittest.TestCase):
    def test_nominal_is_not_release(self):
        a=review(BASE,"candidate-a","dry-flat")
        self.assertEqual((a["structure"],a["geometry"]),("bounded paper load fits","bounded paper gap fits"))
        self.assertFalse(a["real_release"])
    def test_changed_case_cannot_inherit(self):
        a=review(BASE,"candidate-a","slope-paper")
        self.assertEqual((a["structure"],a["geometry"]),("missing bound","missing gap"))
    def test_confirmed_structural_counterexample_and_unknown_gap(self):
        rows=(replace(BASE[0],interval=(Q(6),Q(7))), BASE[1])
        a=review(rows,"candidate-a","dry-flat")
        self.assertEqual((a["structure"],a["geometry"]),("definite paper load excess","missing gap"))
    def test_overlap_not_certainty(self):
        rows=(replace(BASE[0],interval=(Q(3),Q(6))),BASE[1],
              replace(BASE[2],interval=(Q(0),Q(2))))
        a=review(rows,"candidate-a","dry-flat")
        self.assertEqual((a["structure"],a["geometry"]),("load interval unresolved","gap interval unresolved"))
    def test_closed_boundaries_and_duplicate(self):
        rows=(replace(BASE[0],interval=(Q(2),Q(4))),BASE[1],
              replace(BASE[2],interval=(MIN,MIN)))
        self.assertEqual(review(rows,"candidate-a","dry-flat")["geometry"],"bounded paper gap fits")
        self.assertEqual(review(rows,"candidate-a","dry-flat")["structure"],"bounded paper load fits")
        with self.assertRaises(ValueError): review((*BASE,BASE[0]),"candidate-a","dry-flat")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(review(BASE,"candidate-a","dry-flat"))
        print(review(BASE,"candidate-a","slope-paper"))
        print(review((replace(BASE[0],interval=(Q(6),Q(7))),BASE[1]),"candidate-a","dry-flat"))
        print("All data synthetic. No real operation or qualification.")
    else: sys.exit("use --test or no argument")
