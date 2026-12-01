"""Exact paper-only preview. No hardware, framework, filesystem output or clock."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

DT=F(1,4)
LIMIT=F(1)
MAX_AGE=2


@dataclass(frozen=True)
class Plan:
    uid: int
    stamp: int
    speed: F
    session: str="paper-A"
    unit: str="fictional-length/fictional-time"


def scaling(x):
    return type(x) is int or isinstance(x,F)


def tick(x):
    return type(x) is int and x>=0


class Preview:
    def __init__(self):
        self.v=F(0)
        self.evaluated=-1
        self.used_id=-1
        self.used_stamp=-1

    def review(self,now,plan,accel):
        if not tick(now) or now<=self.evaluated:
            return "NONFORWARD_EVALUATION",None
        gap=now>self.evaluated+1
        self.evaluated=now
        if gap:
            return "MISSED_WINDOW_NO_CATCH_UP",None
        if plan is None:
            return "NO_PLAN",None
        if (not isinstance(plan,Plan) or not tick(plan.uid) or not tick(plan.stamp)
            or plan.session!="paper-A" or plan.unit!="fictional-length/fictional-time"
            or not scaling(plan.speed) or not scaling(accel) or accel<0):
            return "INVALID_PAPER_INPUT",None
        age=now-plan.stamp
        if age<0:
            return "FUTURE_PLAN",None
        if age>MAX_AGE:
            return "EXPIRED_PLAN",None
        if plan.uid<=self.used_id or plan.stamp<self.used_stamp:
            return "REPLAY_OR_REORDER",None
        step=F(accel)*DT
        lo=max(-LIMIT,self.v-step)
        hi=min(LIMIT,self.v+step)
        requested=F(plan.speed)
        out=min(max(lo,requested),hi)
        self.v=out
        self.used_id,self.used_stamp=plan.uid,plan.stamp
        return "SIMULATED_PREVIEW_ONLY",out


class Checks(unittest.TestCase):
    def test_varying_acceleration_and_reversal(self):
        p=Preview()
        trace=[p.review(t,Plan(t,t,v),a)[1] for t,(v,a) in enumerate(
            [(F(4,5),F(1,2)),(F(4,5),F(3,2)),(-1,1),(0,0)])]
        self.assertEqual(trace,[F(1,8),F(1,2),F(1,4),F(1,4)])

    def test_independent_grid_optimal_feasible_projection(self):
        for prior in (F(-1),F(-3,8),F(0),F(3,8),F(1)):
            for a in (0,F(1,2),1,4):
                for t in (F(-2),F(-3,4),F(0),F(3,4),F(2)):
                    p=Preview()
                    p.v=prior
                    status,out=p.review(0,Plan(0,0,t),a)
                    allowed=[F(j,8) for j in range(-8,9) if abs(F(j,8)-prior)<=a/4]
                    self.assertEqual(status,"SIMULATED_PREVIEW_ONLY")
                    self.assertIn(out,allowed)
                    self.assertEqual(abs(out-t),min(abs(v-t) for v in allowed))

    def test_age_boundaries_and_future_fail_without_new_output(self):
        p=Preview()
        p.review(0,Plan(0,0,F(1,4)),1)
        self.assertEqual(p.review(1,Plan(1,2,0),1),("FUTURE_PLAN",None))
        self.assertEqual(p.review(2,Plan(1,0,F(1,2)),1),("SIMULATED_PREVIEW_ONLY",F(1,2)))
        self.assertEqual(p.review(3,Plan(2,0,0),1),("EXPIRED_PLAN",None))
        self.assertEqual(p.v,F(1,2))

    def test_invalid_fields_never_generate_output(self):
        for bad,a in ((Plan(1,0,True),1),(Plan(1,0,float("nan")),1),
                       (Plan(1,0,1,unit="rpm"),1),(Plan(1,0,1,session="other"),1),
                       (Plan(True,0,0),1),(Plan(1,True,0),1),(Plan(1,0,0),-1)):
            p=Preview()
            self.assertEqual(p.review(0,bad,a),("INVALID_PAPER_INPUT",None))
            self.assertEqual((p.v,p.used_id),(0,-1))

    def test_replay_and_newer_id_with_retrograde_source_time(self):
        p=Preview()
        p.review(0,None,1)
        p.review(1,Plan(10,1,1),1)
        self.assertEqual(p.review(2,Plan(10,2,1),1),("REPLAY_OR_REORDER",None))
        self.assertEqual(p.review(3,Plan(11,0,1),1),("EXPIRED_PLAN",None))
        self.assertEqual(p.review(4,Plan(11,3,1),1),("SIMULATED_PREVIEW_ONLY",F(1,2)))
        self.assertEqual(p.review(5,Plan(12,3,1),1),("SIMULATED_PREVIEW_ONLY",F(3,4)))
        q=Preview()
        q.review(0,None,1)
        q.review(1,Plan(20,1,1),1)
        self.assertEqual(q.review(2,Plan(21,0,1),1),("REPLAY_OR_REORDER",None))

    def test_missed_tick_does_not_accumulate_allowance(self):
        p=Preview()
        p.review(0,Plan(0,0,1),1)
        self.assertEqual(p.review(4,Plan(1,4,1),1),("MISSED_WINDOW_NO_CATCH_UP",None))
        self.assertEqual(p.review(4,Plan(1,4,1),1),("NONFORWARD_EVALUATION",None))
        self.assertEqual(p.review(5,Plan(1,5,1),1),("SIMULATED_PREVIEW_ONLY",F(1,2)))


if __name__=="__main__":
    p=Preview()
    for t,(v,a) in enumerate([(F(4,5),F(1,2)),(F(4,5),F(3,2)),(-1,1),(0,0)]):
        print("SYNTHETIC",t,"target",v,"a cap",a,p.review(t,Plan(t,t,v),a))
    unittest.main(verbosity=2)
