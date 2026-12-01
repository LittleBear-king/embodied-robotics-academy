"""Inert ledgers; not a measurement, network client or robot workflow."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Row:
    ident: str
    mature: bool
    status: str


def summarize(rows):
    categories=("success","failure","not_executed","unknown")
    seen=set()
    groups={k:[] for k in categories+("immature",)}
    for r in rows:
        if not r.ident or r.ident in seen or r.status not in categories+("running",):
            raise ValueError("bad row identity or state")
        if r.mature == (r.status=="running"):
            raise ValueError("status not allowed in maturity class")
        seen.add(r.ident)
        groups[r.status if r.mature else "immature"].append(r.ident)
    n=sum(len(groups[k]) for k in categories)
    success,failure,none,unknown=(len(groups[k]) for k in categories)
    proved=success+failure
    return groups, {
        "known_processed":Q(success,proved) if proved else None,
        "known_coverage":Q(proved+none,n) if n else None,
        "overall_success_bound":(Q(success,n),Q(success+unknown,n)) if n else None
    }


A=tuple(Row(str(i),True,s) for i,s in enumerate(
    ("success","success","success","failure","not_executed","not_executed","unknown","unknown")
))+(Row("9",False,"running"),)
B=(Row("a",True,"success"),)+tuple(Row(str(i),True,"not_executed") for i in range(7))


class Checks(unittest.TestCase):
    def test_denominators(self):
        _, rates=summarize(A)
        self.assertEqual(rates,{"known_processed":Q(3,4),"known_coverage":Q(3,4),
                                "overall_success_bound":(Q(3,8),Q(5,8))})

    def test_conditionals_reverse_ranking(self):
        _, rates_a=summarize(A)
        _, rates_b=summarize(B)
        self.assertGreater(rates_b["known_processed"],rates_a["known_processed"])
        self.assertLess(rates_b["overall_success_bound"][1],rates_a["overall_success_bound"][0])

    def test_undefined_not_zero(self):
        _, rates=summarize((Row("only",False,"running"),))
        self.assertTrue(all(v is None for v in rates.values()))
        _, rates=summarize((Row("only",True,"unknown"),))
        self.assertIsNone(rates["known_processed"])
        self.assertEqual(rates["overall_success_bound"],(0,1))

    def test_identity_conservation_and_disjointness(self):
        groups,_=summarize(A)
        self.assertCountEqual(sum(groups.values(),[]),[r.ident for r in A])
        self.assertEqual(groups["unknown"],["6","7"])
        self.assertEqual(groups["not_executed"],["4","5"])

    def test_reject_invalid_update(self):
        for rows in (A+(A[0],),(Row("",True,"success"),),(Row("q",True,"running"),),
                     (Row("r",False,"failure"),)):
            with self.assertRaises(ValueError):
                summarize(rows)


if __name__=="__main__":
    unittest.main(verbosity=2)
