"""Toy data fault controls with independent reference values. Offline only."""
from dataclasses import dataclass, replace
from math import hypot
import sys
import unittest


@dataclass(frozen=True)
class Inputs:
    gradients: tuple[tuple[int,int], ...] | None
    times: tuple[int,...] | None
    dynamic_present: bool | None
    static_occupied: bool | None


BASE=Inputs(((1,0),(0,1),(1,0),(0,1)),(0,1,2),False,False)
REF_TIME=(0,1,2)
CASES={
 "baseline":BASE,
 "low-texture":replace(BASE,gradients=((0,0),)*4),
 "parallel-edge":replace(BASE,gradients=((2,0),)*4),
 "time-offset":replace(BASE,times=(1,2,3)),
 # Keep direct visibility true in the specific clean vs polluted pair below.
 "dynamic-clean":replace(BASE,dynamic_present=True),
 "dynamic-pollution":replace(BASE,dynamic_present=True,static_occupied=True),
 "missing-visual":replace(BASE,gradients=None),
 "missing-time":replace(BASE,times=None),
 "missing-dynamic":replace(BASE,dynamic_present=None,static_occupied=True),
}


def checks(s):
    if s.gradients is None:
        eig=None
    elif not s.gradients:
        raise ValueError("empty gradients are not a measured window")
    else:
        a=sum(x*x for x,y in s.gradients)
        b=sum(x*y for x,y in s.gradients)
        d=sum(y*y for x,y in s.gradients)
        eig=(a+d-hypot(a-d,2*b))/2
    if s.times is not None and (len(s.times)!=len(REF_TIME) or any(a>=b for a,b in zip(s.times,s.times[1:]))):
        raise ValueError("incompatible synthetic timestamp record")
    skew=max(abs(a-b) for a,b in zip(REF_TIME,s.times)) if s.times is not None else None
    leaked=None if None in (s.dynamic_present,s.static_occupied) else int(s.dynamic_present and s.static_occupied)
    nums=(eig,skew,leaked)
    modes=tuple("unknown" if x is None else "support" if ok(x) else "contradiction"
                for x,ok in zip(nums,(lambda v:v>=1,lambda v:v==0,lambda v:v==0)))
    return nums,modes


class Test(unittest.TestCase):
    def test_independent_orthogonal_zero_and_rank_one(self):
        self.assertEqual(checks(BASE),((2,0,0),("support",)*3))
        for name in ("low-texture","parallel-edge"):
            self.assertEqual(checks(CASES[name]),
                             ((0,0,0),("contradiction","support","support")))

    def test_independent_time_and_same_observation_dynamic_pair(self):
        self.assertEqual([b-a for a,b in zip(REF_TIME,CASES["time-offset"].times)],[1,1,1])
        self.assertEqual(checks(CASES["time-offset"]),((2,1,0),("support","contradiction","support")))
        clean,dirty=(CASES[k] for k in ("dynamic-clean","dynamic-pollution"))
        self.assertEqual(replace(clean,static_occupied=True),dirty)
        self.assertEqual(checks(clean)[0],(2,0,0))
        self.assertEqual(checks(dirty),((2,0,1),("support","support","contradiction")))

    def test_missing_record_counted_not_claimed_as_pass_or_failure(self):
        states=[checks(CASES[k])[1] for k in CASES]
        self.assertEqual(sum("unknown" in r for r in states),3)
        self.assertEqual(sum("contradiction" in r for r in states),4)
        for n,k in enumerate(("missing-visual","missing-time","missing-dynamic")):
            nums,states=checks(CASES[k])
            self.assertIsNone(nums[n])
            self.assertEqual(states[n],"unknown")

    def test_wrong_temporal_order_is_invalid_not_a_counterexample(self):
        with self.assertRaises(ValueError):
            checks(replace(BASE,times=(0,2,1)))
        with self.assertRaises(ValueError):
            checks(replace(BASE,gradients=()))


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        rows=[(k,*checks(s)) for k,s in CASES.items()]
        for row in rows: print(row)
        print("contradiction rows",sum("contradiction" in row[2] for row in rows),
              "unknown rows",sum("unknown" in row[2] for row in rows))
    else:
        raise SystemExit("usage: claim_faults.py [--test]")
