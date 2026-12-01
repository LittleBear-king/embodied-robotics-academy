"""Synthetic discrepancy intervals and exact corner checks. Not a field rating."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Gap:
    role: str
    box: tuple | None
    evidence: str

NOMINAL=Q(5)
BASE=(
    Gap("sensor",(Q(-1),Q(1,2)),"paper sensor pair"),
    Gap("ground",(Q(-1,2),Q(0)),"paper surface pair"),
    Gap("audience",(Q(-1),Q(0)),"paper role review"),
)
FIELD=BASE[:2]+(Gap("audience",None,"not observed"),)

def assess(nominal,rows,target=Q(3)):
    if not isinstance(nominal,Q) or not isinstance(target,Q):
        raise ValueError("exact synthetic scores required")
    if len(rows)!=3 or {r.role for r in rows}!={"sensor","ground","audience"}:
        raise ValueError("need three separate roles")
    unknown=[]
    for row in rows:
        if not row.evidence or (row.box is not None and
           (len(row.box)!=2 or any(not isinstance(v,Q) for v in row.box)
            or row.box[0]>row.box[1])):
            raise ValueError("invalid evidence or interval")
        if row.box is None: unknown.append(row.role)
    if unknown: return "unknown roles",None,tuple(unknown)
    lo=nominal+sum(r.box[0] for r in rows)
    hi=nominal+sum(r.box[1] for r in rows)
    state=("within synthetic bound" if lo>=target else
           "below throughout synthetic box" if hi<target else "straddles synthetic target")
    return state,(lo,hi),()

class Tests(unittest.TestCase):
    def test_independent_corner_extrema(self):
        actual=[NOMINAL+sum(v) for v in product(*(r.box for r in BASE))]
        self.assertEqual(assess(NOMINAL,BASE),
                         ("straddles synthetic target",(Q(5,2),Q(11,2)),()))
        self.assertEqual((min(actual),max(actual)),assess(NOMINAL,BASE)[1])
    def test_unknown_not_zero(self):
        self.assertEqual(assess(NOMINAL,FIELD),("unknown roles",None,("audience",)))
        assumed=FIELD[:2]+(Gap("audience",(Q(0),Q(0)),"hypothetical only"),)
        self.assertEqual(assess(NOMINAL,assumed)[0],"within synthetic bound")
    def test_closed_threshold(self):
        self.assertEqual(assess(NOMINAL,BASE,Q(5,2))[0],"within synthetic bound")
        self.assertEqual(assess(NOMINAL,BASE,Q(6))[0],"below throughout synthetic box")
        self.assertEqual(assess(NOMINAL,BASE,Q(11,2))[0],"straddles synthetic target")
    def test_invalid_and_duplicate_roles(self):
        for rows in (BASE[:2]+(BASE[0],),
                     BASE[:2]+(Gap("audience",(Q(2),Q(1)),"invalid"),)):
            with self.assertRaises(ValueError): assess(NOMINAL,rows)
    def test_scope_roles_are_order_invariant_in_box(self):
        self.assertEqual(assess(NOMINAL,BASE),assess(NOMINAL,BASE[::-1]))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("complete synthetic bound",assess(NOMINAL,BASE))
        print("partial virtual field",assess(NOMINAL,FIELD))
        print("No site approval, deployment, or field risk estimate.")
    else: sys.exit("use --test or no argument")
