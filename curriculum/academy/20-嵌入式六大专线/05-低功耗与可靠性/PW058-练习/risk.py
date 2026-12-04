from fractions import Fraction as F
from collections import Counter
import unittest


VALID={"failure","planned","lost","degraded-withdrawal"}


def audit(rows, *, independent_censoring=False):
    """Same-origin cohort, elapsed time, failure wins ties with censoring."""
    used=set()
    at_time={}
    reasons=Counter()
    for key,elapsed,kind in rows:
        t=F(elapsed)
        if not key or key in used or t<0 or kind not in VALID:
            raise ValueError("invalid exit record")
        used.add(key)
        at_time.setdefault(t,Counter())[kind]+=1
        reasons[kind]+=1
    if not used:
        raise ValueError("empty cohort")
    if independent_censoring and reasons["degraded-withdrawal"]:
        raise ValueError("unresolved failure-related withdrawal")
    risk=len(used)
    surv=F(1)
    log=[]
    for t,exits in sorted(at_time.items()):
        deaths=exits["failure"]
        withdrawn=sum(exits.values())-deaths
        if independent_censoring:
            surv*=F(risk-deaths,risk)
        log.append((t,risk,deaths,withdrawn,surv if independent_censoring else None))
        risk-=deaths+withdrawn
    return log,dict(reasons)


MAIN=[("a",2,"failure"),("b",3,"planned"),("c",5,"failure"),
      ("d",5,"planned"),("e",7,"failure"),("f",8,"planned")]


class Tests(unittest.TestCase):
    def test_risk_and_ties(self):
        audit_log,reasons=audit(reversed(MAIN),independent_censoring=True)
        self.assertEqual(audit_log,[(2,6,1,0,F(5,6)),(3,5,0,1,F(5,6)),
                                    (5,4,1,1,F(5,8)),(7,2,1,0,F(5,16)),
                                    (8,1,0,1,F(5,16))])
        self.assertEqual(reasons,{"failure":3,"planned":3})

    def test_blocked_and_all_censored(self):
        self.assertIsNone(audit(MAIN)[0][-1][-1])
        self.assertEqual(audit([("a",2,"planned"),("b",3,"planned")],
                               independent_censoring=True)[0][-1][-1],1)
        with self.assertRaises(ValueError):
            audit([("x",2,"degraded-withdrawal")],independent_censoring=True)
        self.assertEqual(audit([("x",2,"degraded-withdrawal")])[1],{"degraded-withdrawal":1})

    def test_invalid(self):
        for rows in ([],MAIN+[MAIN[0]],[("x",-1,"lost")],[("x",1,"unknown")]):
            with self.assertRaises(ValueError):
                audit(rows)


if __name__=="__main__":
    unittest.main(verbosity=2)
