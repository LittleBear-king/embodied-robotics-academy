"""Synthetic shift statistics: total versus within and explicit scope."""
from fractions import Fraction as F
from math import sqrt
import unittest

SPEC=(94,106)
SHIFTS=tuple(tuple(m+d for d in (-2,-1,0,1,2)) for m in (96,100,104))


def mean(x):
    return sum(x)/len(x)


def evaluate(groups):
    rows=tuple(tuple(map(F,g)) for g in groups)
    if not rows or any(len(g)<2 for g in rows):
        raise ValueError("nonempty groups of at least two observations required")
    all_y=tuple(x for row in rows for x in row)
    m=mean(all_y)
    total=sum((x-m)**2 for x in all_y)
    within=sum(sum((x-mean(r))**2 for x in r) for r in rows)
    between=sum(len(r)*(mean(r)-m)**2 for r in rows)
    n,k=len(all_y),len(rows)
    return dict(mean=m,n=n,within=within,between=between,total=total,
                s2_within=within/(n-k),s2_overall=total/(n-1))


def indices(m,s2,spec=SPEC):
    if s2<=0 or len(spec)!=2 or spec[0]>=spec[1]:
        raise ValueError("positive variance and ordered two-sided spec required")
    lo,hi=spec
    s=sqrt(s2)
    return (hi-lo)/(6*s),min(hi-m,m-lo)/(3*s)


def raw_total_reference(groups):
    x=[F(a) for g in groups for a in g]
    n=len(x)
    t=sum((a-b)**2 for i,a in enumerate(x) for b in x[i+1:])/n
    return t,t/(n-1)


def presentation(groups,*,window,known_stable=False,representative=False):
    data=evaluate(groups)
    return {
        "window":window,
        "status":"DECLARED_SCOPE_ONLY" if known_stable and representative else "HISTORICAL_DESCRIPTION_ONLY",
        "Pp_Ppk":indices(data["mean"],data["s2_overall"]),
        "within_reference":indices(data["mean"],data["s2_within"]),
        "can_certify_future":False,
    }


class Test(unittest.TestCase):
    def test_exact_decomposition_independent_raw_path(self):
        d=evaluate(SHIFTS)
        self.assertEqual((d["mean"],d["within"],d["between"],d["total"]),(100,30,160,190))
        self.assertEqual((d["s2_within"],d["s2_overall"]),(F(5,2),F(95,7)))
        self.assertEqual(raw_total_reference(SHIFTS),(190,F(95,7)))
        self.assertEqual(d["within"]+d["between"],d["total"])

    def test_overall_center_hides_shift_margins(self):
        d=evaluate(SHIFTS)
        pp,ppk=indices(d["mean"],d["s2_overall"])
        self.assertEqual(pp,ppk)
        self.assertLess(pp,indices(d["mean"],d["s2_within"])[0])
        for i in (0,2):
            m=evaluate((SHIFTS[i],))
            cp,cpk=indices(m["mean"],m["s2_overall"])
            self.assertAlmostEqual(cpk,cp/3)

    def test_sampling_changes_question(self):
        two=evaluate(SHIFTS[:2])
        self.assertEqual((two["mean"],two["s2_overall"]),(98,F(20,3)))
        center=evaluate((SHIFTS[1],))
        self.assertEqual((center["mean"],center["s2_overall"]),(100,F(5,2)))
        full=evaluate(SHIFTS)
        self.assertGreater(indices(center["mean"],center["s2_overall"])[0],
                           indices(full["mean"],full["s2_overall"])[0])

    def test_permutation_keeps_number_not_chronology(self):
        self.assertEqual(evaluate(SHIFTS[::-1]),evaluate(SHIFTS))
        interleaved=tuple(zip(*SHIFTS))
        full=evaluate(SHIFTS)
        alt=evaluate(interleaved)
        self.assertEqual(full["s2_overall"],alt["s2_overall"])
        self.assertNotEqual(full["s2_within"],alt["s2_within"])
        self.assertEqual((alt["within"],alt["s2_within"]),(160,16))

    def test_no_future_claim_from_descriptive_p(self):
        for stable,repr_ in ((False,False),(False,True),(True,False)):
            self.assertEqual(presentation(SHIFTS,window="paper 3 shifts",known_stable=stable,
                                          representative=repr_)["status"],"HISTORICAL_DESCRIPTION_ONLY")
        self.assertFalse(presentation(SHIFTS,window="paper 3 shifts",known_stable=True,
                                      representative=True)["can_certify_future"])

    def test_degenerate_refusal(self):
        for g in ((),((1,),)):
            with self.assertRaises(ValueError):
                evaluate(g)
        with self.assertRaises(ValueError):
            indices(100,F(0))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        print("synthetic; no process certification", evaluate(SHIFTS))
        for g,label in ((SHIFTS,"three shifts"),(SHIFTS[:2],"first two"),((SHIFTS[1],),"center shift only")):
            print(presentation(g,window=label))
    else:
        unittest.main()
