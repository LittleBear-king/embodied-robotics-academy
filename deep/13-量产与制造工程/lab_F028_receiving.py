"""Fictional teaching example, not a standard or an actual disposition system."""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import comb
import unittest


PLAN_IDS = (2,5,8,13,19)
LOT = "L-teaching/R08"
LOW, HIGH = 19900, 20100   # synthetic micrometers
ACCEPT_LIMIT = 1


@dataclass(frozen=True)
class Batch:
    key: str
    identities: tuple[int,...]
    source_link: str | None
    identity_confirmed: bool


@dataclass(frozen=True)
class Measurement:
    lot: str
    serial: int
    um: int | None
    verified: bool = True


BATCH = Batch(LOT,tuple(range(1,21)),"Q-synthetic/17",True)
BASE = tuple(Measurement(LOT,i,20000) for i in PLAN_IDS)


def inspect(batch, records):
    """Teaching state, facts visible separately; no actions performed."""
    if not batch.identity_confirmed or len(batch.identities)!=20 or len(set(batch.identities))!=20:
        return "hold: identity or population unresolved", ()
    if not batch.source_link or not batch.source_link.strip():
        return "hold: required source document missing", ()
    if not set(PLAN_IDS)<=set(batch.identities):
        return "hold: designated sample not in lot", ()
    match={}
    for r in records:
        if r.lot!=batch.key or r.serial not in PLAN_IDS or r.serial in match:
            return "hold: mixed lot, substituted sample, or duplicate", ()
        match[r.serial]=r
    bad=tuple(i for i in PLAN_IDS if i in match and match[i].verified
              and type(match[i].um) is int and not LOW <= match[i].um <= HIGH)
    if any(i not in match or type(match[i].um) is not int or not match[i].verified
           for i in PLAN_IDS):
        return "hold: missing or invalid measurement", bad
    if len(bad)>ACCEPT_LIMIT:
        return "reject candidate: defect count exceeds teaching plan", bad
    return "accept candidate under this teaching plan only", bad


def choose(n,k):
    return comb(n,k) if 0<=k<=n else 0


def pa(npop, ndef, ndraw, c):
    if not (0<=ndef<=npop and 0<ndraw<=npop and 0<=c<=ndraw):
        raise ValueError("invalid sampling inputs")
    return Fraction(sum(choose(ndef,k)*choose(npop-ndef,ndraw-k)
                        for k in range(c+1)),comb(npop,ndraw))


class Tests(unittest.TestCase):
    def test_paper_accept_and_boundaries(self):
        r=(replace(BASE[0],um=LOW),replace(BASE[1],um=HIGH))+BASE[2:]
        self.assertEqual(inspect(BATCH,r),("accept candidate under this teaching plan only",()))
        self.assertTrue(inspect(BATCH,(replace(BASE[0],um=19899),)+BASE[1:])[0].startswith("accept"))

    def test_reject_exactly_two_confirmed_bad(self):
        r=(replace(BASE[0],um=19899),replace(BASE[1],um=20101))+BASE[2:]
        self.assertEqual(inspect(BATCH,r),
                         ("reject candidate: defect count exceeds teaching plan",(2,5)))

    def test_missing_invalid_or_unverified_are_not_pass(self):
        r=(replace(BASE[0],um=19899),replace(BASE[1],um=20101))+BASE[2:]
        self.assertEqual(inspect(BATCH,r[:-1]),("hold: missing or invalid measurement",(2,5)))
        for m in (replace(BASE[0],um=None),replace(BASE[0],um=float("nan")),
                  replace(BASE[0],verified=False)):
            self.assertTrue(inspect(BATCH,(m,)+BASE[1:])[0].startswith("hold"))

    def test_hold_traceability_scope_and_selection(self):
        for b in (replace(BATCH,source_link=None),replace(BATCH,identity_confirmed=False),
                  replace(BATCH,identities=tuple(range(1,20))+(19,))):
            self.assertTrue(inspect(b,BASE)[0].startswith("hold"))
        for r in ((replace(BASE[0],lot="Another"),)+BASE[1:],
                  (replace(BASE[0],serial=4),)+BASE[1:],BASE+(BASE[0],)):
            self.assertIn("mixed lot",inspect(BATCH,r)[0])

    def test_hypergeometric_exact_risk_against_enumeration(self):
        from itertools import combinations
        for defects in (0,2,5,20):
            true=sum(sum(i<defects for i in ids)<=1 for ids in combinations(range(20),5))
            self.assertEqual(pa(20,defects,5,1),Fraction(true,comb(20,5)))
        self.assertEqual(pa(20,2,5,1),Fraction(18,19))
        self.assertEqual(pa(20,5,5,1),Fraction(819,1292))
        self.assertGreater(pa(20,2,5,1),pa(20,5,5,1))

    def test_random_risk_is_not_a_probability_of_this_batch(self):
        # Pick only known-good units in this synthetic example to show sampling bias.
        self.assertEqual(sum(i<5 for i in (5,6,7,8,9)),0)
        self.assertLess(pa(20,5,5,1),1)
        self.assertEqual(pa(20,1,5,1),1)


if __name__=="__main__":
    bad=(replace(BASE[0],um=19899),replace(BASE[1],um=20101))+BASE[2:]
    for label,b,r in (("complete",BATCH,BASE),("two adverse",BATCH,bad),
                      ("trace absent",replace(BATCH,source_link=None),BASE),
                      ("partial adverse",BATCH,bad[:-1])):
        print(label,inspect(b,r))
    for d in range(0,11,1):
        print("known D",d,"P(paper acceptance)",f"{float(pa(20,d,5,1)):.6f}")
    unittest.main()
