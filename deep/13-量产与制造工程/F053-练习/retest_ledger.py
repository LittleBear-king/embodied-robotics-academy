"""Synthetic production observation ledger; no actual triggers or approvals."""
from dataclasses import dataclass
from collections import Counter
import sys
import unittest


@dataclass(frozen=True)
class Trial:
    ident: str
    trigger: bool | None
    good: bool | None


@dataclass(frozen=True)
class Case:
    unit: str
    first: Trial | None
    next: Trial | None = None
    retest_authorized: bool = False


def classify_attempt(t):
    if t is None:
        return "missing"
    if t.trigger is False:
        return "trigger_failed"
    if t.trigger is None or t.good is None:
        return "unevaluated"
    return "pass" if t.good else "fail"


def review(c):
    first=classify_attempt(c.first)
    second=classify_attempt(c.next)
    if c.next is not None:
        if c.first is not None and c.next.ident==c.first.ident:
            second="duplicate"
        elif not c.retest_authorized or first not in ("fail","trigger_failed","unevaluated"):
            second="not_authorized"
    if first=="pass":
        outcome="first_pass"
    elif second=="pass":
        outcome="retest_pass"
    elif first=="fail" or second=="fail":
        outcome="hold"
    else:
        outcome="pending"
    return first,second,outcome


DATA=(
    Case("U01",Trial("1a",True,True)),
    Case("U02",Trial("2a",True,False),Trial("2b",True,True),True),
    Case("U03",Trial("3a",False,True),Trial("3b",True,True),True),
    Case("U04",Trial("4a",True,False),Trial("4a",True,True),True),
    Case("U05",Trial("5a",True,False),Trial("5b",True,True),False),
    Case("U06",None),
    Case("U07",Trial("7a",True,False),Trial("7b",True,False),True),
    Case("U08",Trial("8a",None,True)),
    Case("U09",Trial("9a",False,None),Trial("9b",False,None),True),
    Case("U10",Trial("10a",True,True),Trial("10b",True,False),True),
)


class Tests(unittest.TestCase):
    def test_separate_first_and_final_counts(self):
        results=[review(c) for c in DATA]
        self.assertEqual(Counter(r[0] for r in results),
                         {"pass":2,"fail":4,"trigger_failed":2,"missing":1,"unevaluated":1})
        self.assertEqual(Counter(r[2] for r in results),
                         {"first_pass":2,"retest_pass":2,"hold":3,"pending":3})

    def test_trigger_no_product_result(self):
        self.assertEqual(classify_attempt(Trial("x",False,True)),"trigger_failed")
        self.assertEqual(classify_attempt(Trial("y",None,False)),"unevaluated")
        self.assertEqual(review(DATA[8]),("trigger_failed","trigger_failed","pending"))

    def test_no_rewrite_on_success(self):
        self.assertEqual(review(DATA[1]),("fail","pass","retest_pass"))
        self.assertEqual(review(DATA[2]),("trigger_failed","pass","retest_pass"))

    def test_duplicate_and_scope(self):
        self.assertEqual(review(DATA[3]),("fail","duplicate","hold"))
        self.assertEqual(review(DATA[4]),("fail","not_authorized","hold"))
        self.assertEqual(review(DATA[9]),("pass","not_authorized","first_pass"))

    def test_absent_does_not_count_as_later_first(self):
        c=Case("M",None,Trial("b",True,True),True)
        self.assertEqual(review(c),("missing","not_authorized","pending"))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for case in DATA:
            print(case.unit,*review(case))
    else:
        raise SystemExit("usage: retest_ledger.py [--test]")
