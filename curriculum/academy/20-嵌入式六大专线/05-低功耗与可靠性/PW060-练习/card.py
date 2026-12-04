from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Evidence:
    identity: str
    scope: str
    origin: str
    state: str


NEEDS = ("contract","window","joint","exposure","cohort","domain","withdrawal","unit")


def judge(records, *, scope, limit, interval, claim):
    if not scope or claim not in ("synthetic","deployment"):
        raise ValueError("unknown scope or claim")
    found={}
    for e in records:
        if (e.identity in found or e.identity not in NEEDS
                or e.origin not in ("synthetic","measurement","missing")
                or e.state not in ("supported","unknown","contradicted")):
            raise ValueError("invalid evidence record")
        found[e.identity]=e
    gaps=[]
    for k in NEEDS:
        e=found.get(k)
        if e is None or e.origin=="missing" or e.state=="unknown":
            gaps.append((k,"missing-or-unknown"))
        elif e.scope!=scope:
            gaps.append((k,"wrong-scope"))
        elif e.state=="contradicted":
            gaps.append((k,"contradicted"))
        elif e.origin!=("synthetic" if claim=="synthetic" else "measurement"):
            gaps.append((k,"wrong-origin"))
    if limit is None or interval is None:
        gaps.append(("decision","missing-or-unknown"))
    else:
        lo,hi=map(F,interval)
        target=F(limit)
        if not 0<=lo<=hi<=1 or not 0<=target<=1:
            raise ValueError("invalid risk interval")
    if gaps:
        return "blocked",tuple(gaps)
    if claim=="deployment":
        return "external-review-required",()
    return ("synthetic-met" if hi<=target else "synthetic-over" if lo>target
            else "synthetic-undetermined"),()


GOLD=[Evidence(k,"demo-v1","synthetic","supported") for k in NEEDS]


class Tests(unittest.TestCase):
    def test_synthetic_threshold(self):
        for target,status in (("1/50","synthetic-over"),("1/20","synthetic-undetermined"),
                              ("1/10","synthetic-met")):
            self.assertEqual(judge(GOLD,scope="demo-v1",limit=target,
                                   interval=("1/20","1/10"),claim="synthetic"),(status,()))

    def test_real_never_auto_released(self):
        a=judge(GOLD,scope="demo-v1",limit="1/10",interval=(0,"1/20"),claim="deployment")
        self.assertEqual(a,("blocked",tuple((k,"wrong-origin") for k in NEEDS)))
        mock=[replace(e, origin="measurement") for e in GOLD]
        self.assertEqual(judge(mock,scope="demo-v1",limit="1/10",interval=(0,"1/20"),
                               claim="deployment"),("external-review-required",()))

    def test_missing_mismatched_and_contradictions(self):
        a=[replace(GOLD[0],scope="demo-v2"),replace(GOLD[1],state="contradicted"),*GOLD[2:-1]]
        expected=(("contract","wrong-scope"),("window","contradicted"),
                  ("unit","missing-or-unknown"),("decision","missing-or-unknown"))
        self.assertEqual(judge(a,scope="demo-v1",limit=None,interval=None,claim="synthetic"),
                         ("blocked",expected))
        with self.assertRaises(ValueError):
            judge(GOLD+GOLD,scope="demo-v1",limit=0,interval=(0,1),claim="synthetic")
        with self.assertRaises(ValueError):
            judge(GOLD,scope="demo-v1",limit=0,interval=(1,0),claim="synthetic")


if __name__=="__main__":
    unittest.main(verbosity=2)
