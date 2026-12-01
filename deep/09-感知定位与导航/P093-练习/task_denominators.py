"""Fixed offline cohort with overlapping navigation outcome reasons."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Run:
    identity: str
    reached: bool | None
    compliant: bool | None
    trace_complete: bool
    length: Q | None
    progress: Q | None


def ratio(a,b):
    return Q(a,b) if b else None


def row(r):
    if (not r.identity or any(x is not None and type(x) is not bool
                              for x in (r.reached,r.compliant))
        or type(r.trace_complete) is not bool or (r.trace_complete != (r.length is not None))
        or (r.length is not None and r.length < 0)):
        raise ValueError("invalid audit evidence")
    reasons = []
    if r.reached is False:
        reasons.append("not_reached")
    if r.compliant is False:
        reasons.append("noncompliant")
    if r.reached is None or r.compliant is None or not r.trace_complete:
        reasons.append("evidence_missing")
    status = ("failure" if r.reached is False or r.compliant is False else
              "unknown" if reasons else "success")
    return status,tuple(reasons)


def report(runs):
    runs = tuple(runs)
    if len({r.identity for r in runs}) != len(runs):
        raise ValueError("duplicate task identity")
    entries = tuple((r.identity,*row(r)) for r in runs)
    states = Counter(status for _,status,_ in entries)
    reasons = Counter(reason for _,_,rs in entries for reason in rs)
    n, success, failed, unknown = len(entries),states["success"],states["failure"],states["unknown"]
    lengths = [r.length for (_,st,_),r in zip(entries,runs) if st=="success"]
    progress = [r.progress for r in runs if r.progress is not None]
    return {"counts":(n,success,failed,unknown),"success_all":ratio(success,n),
            "success_decided":ratio(success,success+failed),
            "evidence_completion_bounds":(ratio(success,n),ratio(success+unknown,n)),
            "reason_counts":dict(reasons),
            "successful_observed_mean_length":ratio(sum(lengths),len(lengths)),
            "length_count":len(lengths),
            "progress_ratio":ratio(sum(p >= 1 for p in progress),len(progress)),
            "progress_count":len(progress),"entries":entries}


COHORT = (
   Run("clear-a",True,True,True,Q(3),Q(2)),
   Run("clear-b",True,True,True,Q(4),Q(2)),
   Run("not-at-goal",False,True,True,Q(3),Q(1,2)),
   Run("bad-at-goal",True,False,True,Q(5,2),Q(2)),
   Run("stuck-bad",False,False,True,Q(4),Q(0)),
   Run("gap-only",None,True,False,None,None),
   Run("proved-bad-and-gap",None,False,False,None,None),
)


class Test(unittest.TestCase):
    def test_independent_counts_and_denominators(self):
        r=report(COHORT)
        self.assertEqual(r["counts"],(7,2,4,1))
        self.assertEqual((r["success_all"],r["success_decided"]),(Q(2,7),Q(1,3)))
        self.assertEqual(r["evidence_completion_bounds"],(Q(2,7),Q(3,7)))
        self.assertEqual(r["reason_counts"],{"not_reached":2,"noncompliant":3,"evidence_missing":2})

    def test_retains_overlapping_failure_and_gap(self):
        self.assertEqual(row(COHORT[-1]),("failure",("noncompliant","evidence_missing")))
        self.assertEqual(row(COHORT[-2]),("unknown",("evidence_missing",)))
        self.assertEqual(row(COHORT[-3]),("failure",("not_reached","noncompliant")))

    def test_lengths_and_progress_use_other_subsets(self):
        r=report(COHORT)
        self.assertEqual((r["successful_observed_mean_length"],r["length_count"]),(Q(7,2),2))
        self.assertEqual((r["progress_ratio"],r["progress_count"]),(Q(3,5),5))
        self.assertIn(("bad-at-goal","failure",("noncompliant",)),r["entries"])

    def test_empty_undefined_and_invalid_ids(self):
        self.assertIsNone(report(())["success_all"])
        self.assertIsNone(report(COHORT[-2:])["progress_ratio"])
        with self.assertRaises(ValueError):
            report((COHORT[0],COHORT[0]))
        with self.assertRaises(ValueError):
            row(Run("invalid",True,True,True,None,None))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for key, value in report(COHORT).items():
            print(key,value)
    else:
        raise SystemExit("usage: task_denominators.py [--test]")
