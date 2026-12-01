"""Paper-only audit of separate reproducibility, engineering, and test claims."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from math import comb
import unittest
import sys

@dataclass(frozen=True)
class Audit:
    target_identity_matches: bool
    independently_reproduced: bool
    boundary_known: bool
    differences: tuple # candidate minus reference; one per independent toy scene
    independent_scenes: bool

BASE=Audit(True,True,True,(Q(0),Q(0),Q(0),Q(0),Q(0),Q(0),Q(0),Q(0)),True)

def sign_lower_tail(values):
    selected=[v for v in values if v!=0]
    if any(not isinstance(x,Q) for x in values):
        raise ValueError("synthetic differences must be exact fractions")
    if not selected:
        return None
    n=len(selected)
    positives=sum(v>0 for v in selected)
    return Q(sum(comb(n,k) for k in range(positives+1)),2**n)

def review(case, minimum_loss=Q(1,4), alpha=Q(1,20)):
    if not isinstance(minimum_loss,Q) or not isinstance(alpha,Q) or minimum_loss<=0 or not 0<alpha<1:
        raise ValueError("declare meaningful loss and significance before paper review")
    flags=[]
    if not case.target_identity_matches: flags.append("wrong candidate")
    if not case.independently_reproduced: flags.append("not independently reproducible")
    if not case.boundary_known: flags.append("engineering boundary unknown")
    if not case.independent_scenes or not case.differences:
        flags.append("comparison scope insufficient")
        return tuple(flags)
    if any(not isinstance(x,Q) for x in case.differences):
        raise ValueError("synthetic differences must be exact fractions")
    tail=sign_lower_tail(case.differences)
    mean=sum(case.differences)/len(case.differences)
    if tail is not None and tail<=alpha and mean<=-minimum_loss:
        flags.append("predeclared material and statistical decline")
    elif mean<=-minimum_loss:
        flags.append("material point decline; statistical support insufficient")
    return tuple(flags) if flags else ("paper review only; no release, no equivalence claim",)

class Tests(unittest.TestCase):
    def test_distinct_blockers(self):
        for edit,reason in (({"independently_reproduced":False},"not independently reproducible"),
                            ({"boundary_known":False},"engineering boundary unknown"),
                            ({"differences":(Q(-1,2),)*8},"predeclared material and statistical decline")):
            self.assertEqual(review(replace(BASE,**edit)),(reason,))
    def test_at_once_not_overwritten(self):
        c=Audit(False,False,False,(Q(-1,2),)*8,True)
        self.assertEqual(len(review(c)),4)
    def test_exact_sign_tail_against_enumeration(self):
        from itertools import product
        a=(Q(-1),)*7+(Q(1),)
        truth=sum(sum(seq)<=1 for seq in product((0,1),repeat=8))
        self.assertEqual(sign_lower_tail(a),Q(truth,256))
        self.assertEqual(sign_lower_tail((Q(-1),)*8),Q(1,256))
    def test_tiny_effect_not_called_material(self):
        c=replace(BASE,differences=(Q(-1,100),)*8)
        self.assertEqual(sign_lower_tail(c.differences),Q(1,256))
        self.assertEqual(review(c),("paper review only; no release, no equivalence claim",))
    def test_zero_not_a_supporting_equivalence_claim(self):
        self.assertIsNone(sign_lower_tail(BASE.differences))
        self.assertIn("no equivalence claim",review(BASE)[0])
        self.assertEqual(review(replace(BASE,independent_scenes=False)),("comparison scope insufficient",))
    def test_small_sample_material_loss_requires_interpretation(self):
        c=replace(BASE,differences=(Q(-1,2),)*2)
        self.assertEqual(sign_lower_tail(c.differences),Q(1,4))
        self.assertEqual(review(c),("material point decline; statistical support insufficient",))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,c in (("shape",BASE),("replay",replace(BASE,independently_reproduced=False)),
                        ("engineering",replace(BASE,boundary_known=False)),
                        ("decline",replace(BASE,differences=(Q(-1,2),)*8))):
            print(label,review(c))
        print("paper evidence only; no actual decision, deployment or release")
    else: sys.exit("use --test or no argument")
