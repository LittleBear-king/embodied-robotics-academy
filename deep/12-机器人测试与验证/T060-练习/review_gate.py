"""Synthetic performance evidence gate; cannot deploy or approve a real workload."""
from dataclasses import dataclass, replace
import sys
import unittest


GROUPS=("cold","warm","steady","tail","timeout","derate","missing")
FIXTURE="duck-paper-v1"


@dataclass(frozen=True)
class Proof:
    group: str
    fixture: str
    expected: int
    observed: int
    witnessed: bool
    reason: str


GOLD=tuple(Proof(g,FIXTURE,8,7 if g=="missing" else 8,True,
                 "one missing opportunity retained" if g=="missing" else "fixed paper observation")
           for g in GROUPS)


def audit(proofs):
    if len({p.group for p in proofs})!=len(proofs) or any(p.group not in GROUPS for p in proofs):
        raise ValueError("wrong group identity")
    lookup={p.group:p for p in proofs}
    out={}
    for g in GROUPS:
        p=lookup.get(g)
        if p is None:
            out[g]="not supplied"
        elif (p.fixture!=FIXTURE or p.expected!=8 or p.observed!=(7 if g=="missing" else 8)
              or type(p.witnessed) is not bool or not p.witnessed or not p.reason.strip()):
            out[g]="incompatible evidence"
        else:
            out[g]="paper witness only"
    return out,tuple(g for g,r in out.items() if r!="paper witness only")


class Checks(unittest.TestCase):
    def test_golden_sections(self):
        rows,remaining=audit(GOLD)
        self.assertEqual(tuple(rows),GROUPS)
        self.assertEqual(remaining,())
        self.assertEqual(set(rows.values()),{"paper witness only"})

    def test_bad_tail_and_absent_derate_remain(self):
        x=list(GOLD)
        x[3]=replace(x[3],fixture="other")
        x.pop(5)
        rows,remaining=audit(x)
        self.assertEqual(remaining,("tail","derate"))
        self.assertEqual((rows["tail"],rows["derate"]),("incompatible evidence","not supplied"))

    def test_missing_not_erased_by_reporting_seven(self):
        bad=GOLD[:-1]+(replace(GOLD[-1],expected=7),)
        self.assertEqual(audit(bad)[1],("missing",))

    def test_groups_distinct_and_reordered(self):
        self.assertEqual(audit(GOLD),audit(GOLD[::-1]))
        with self.assertRaises(ValueError): audit(GOLD+GOLD[:1])

    def test_complete_numbers_not_sufficient(self):
        broken=(replace(GOLD[0],witnessed=False),replace(GOLD[1],reason=""),*GOLD[2:])
        self.assertEqual(audit(broken)[1],("cold","warm"))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print(audit(GOLD))
        print(audit(GOLD[:3]+(replace(GOLD[3],fixture="other"),)+GOLD[4:5]+GOLD[6:]))
    else:
        sys.exit("use --test or no argument")
