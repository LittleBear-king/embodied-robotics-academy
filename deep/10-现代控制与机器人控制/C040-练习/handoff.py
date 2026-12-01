"""Four exact synthetic reports and deterministic virtual-deadline replay."""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import json
import unittest

CAP=F(1,5)
LOW=F(0)
MODEL="C040.integrator.foh.v1"


@dataclass(frozen=True)
class Candidate:
    name: str
    x0: F
    x1: F
    u0: F
    u1: F


def record(name,a,x1=F(0)):
    return Candidate(name,F(0),F(x1),F(a),-F(a))


FALLBACK=record("certified baseline",F(1,2))
OPT=record("analytic candidate",F(4,5))
BAD=record("looks cheap",F(1))
BAD_DYN=record("bad endpoint defect",F(4,5),F(1,100))


def reports(q):
    identity=sha256(("|".join((MODEL,*map(str,(q.x0,q.x1,q.u0,q.u1))))).encode()).hexdigest()
    # Integrate squared linear control mismatch by exact antiderivative.
    v,w=q.u0-1,q.u1+1
    obj=(v*v+v*w+w*w)/3
    def state(t):
        return q.x0+q.u0*t+(q.u1-q.u0)*t*t/2
    forced=state(F(1))
    defect=q.x1-forced
    points=[F(0),F(1)]
    if q.u0!=q.u1:
        turning=-q.u0/(q.u1-q.u0)
        if 0<turning<1:
            points.append(turning)
    extrema=tuple((t,state(t)) for t in sorted(points))
    upper=max(extrema,key=lambda p:p[1])
    lower=min(extrema,key=lambda p:p[1])
    rr={
        "cost":{"tracking_integral": obj},
        "dynamics":{"defect":defect,"initial_violation":abs(q.x0),
                    "terminal_node_violation":abs(q.x1),
                    "terminal_rollout_violation":abs(forced)},
        "path":{"min":lower,"max":upper,"max_violation":max(F(0), upper[1]-CAP,LOW-lower[1])}
    }
    accept=not any(rr["dynamics"].values()) and rr["path"]["max_violation"]==0
    return {"model":MODEL,"digest":identity,"name":q.name,**rr,"eligible":accept}


def deadline(budget, arrival, proposal=OPT, fallback=FALLBACK):
    """Virtual ticks only; arrival models verified-ready time. Boundary is too late."""
    if budget<=0 or arrival<0:
        raise ValueError("invalid virtual times")
    base=reports(fallback) if fallback is not None else None
    base_ok=base is not None and base["eligible"]
    if arrival<budget:
        new=reports(proposal)
        if new["eligible"] and (not base_ok or new["cost"]["tracking_integral"]<=base["cost"]["tracking_integral"]):
            return {"clock":"virtual","budget":budget,"ready":arrival,"status":"CANDIDATE",
                    "published":new["digest"]}
        why="REJECT_OR_NO_IMPROVEMENT"
    else:
        why="DEADLINE"
    return {"clock":"virtual","budget":budget,"ready":arrival,"status":why+("_FALLBACK" if base_ok else "_NO_OUTPUT"),
            "published":base["digest"] if base_ok else None}


class Tests(unittest.TestCase):
    def test_analytic_constrained_optimum(self):
        r=reports(OPT)
        self.assertEqual(r["cost"]["tracking_integral"],F(1,75))
        self.assertEqual(r["path"]["max"],(F(1,2),CAP))
        self.assertTrue(r["eligible"])
        self.assertEqual(reports(FALLBACK)["cost"]["tracking_integral"],F(1,12))
        for a in (F(0),F(1,2),F(79,100),F(81,100),F(1)):
            s=reports(record("independent",a))
            self.assertEqual(s["cost"]["tracking_integral"],(1-a)**2/3)
            if s["eligible"]:
                self.assertLessEqual(r["cost"]["tracking_integral"],s["cost"]["tracking_integral"])

    def test_grid_and_zero_cost_insufficient(self):
        r=reports(BAD)
        self.assertEqual(r["cost"]["tracking_integral"],0)
        self.assertFalse(any(r["dynamics"].values()))
        self.assertEqual(r["path"]["max"],(F(1,2),F(1,4)))
        self.assertEqual(r["path"]["max_violation"],F(1,20))
        self.assertFalse(r["eligible"])

    def test_dynamic_failure_independent_of_valid_path(self):
        r=reports(BAD_DYN)
        self.assertEqual(r["path"]["max_violation"],0)
        self.assertEqual(r["dynamics"]["defect"],F(1,100))
        self.assertFalse(r["eligible"])

    def test_virtual_boundary_and_valid_fallback_only(self):
        self.assertEqual(deadline(10,9)["published"],reports(OPT)["digest"])
        for t in (10,11):
            out=deadline(10,t)
            self.assertEqual(out["status"],"DEADLINE_FALLBACK")
            self.assertEqual(out["published"],reports(FALLBACK)["digest"])
        self.assertEqual(deadline(10,10,fallback=BAD)["status"],"DEADLINE_NO_OUTPUT")
        self.assertEqual(deadline(10,10,fallback=BAD)["published"],None)

    def test_failed_or_more_expensive_candidate_not_published(self):
        for q in (BAD,BAD_DYN,record("expensive",F(0))):
            self.assertEqual(deadline(10,7,q)["status"],"REJECT_OR_NO_IMPROVEMENT_FALLBACK")
        self.assertEqual(deadline(10,7,BAD,None)["status"],"REJECT_OR_NO_IMPROVEMENT_NO_OUTPUT")

    def test_lower_violation_and_tie_policy(self):
        bad=reports(record("negative arch",F(-1,2)))
        self.assertFalse(any(bad["dynamics"].values()))
        self.assertEqual(bad["path"]["min"],(F(1,2),F(-1,8)))
        self.assertEqual(bad["path"]["max_violation"],F(1,8))
        self.assertFalse(bad["eligible"])
        same=record("alternate label",F(1,2))
        self.assertEqual(deadline(10,9,same)["status"],"CANDIDATE")

    def test_identity_does_not_depend_on_display_name(self):
        self.assertEqual(reports(record("renamed",F(4,5)))["digest"],reports(OPT)["digest"])
        self.assertNotEqual(reports(BAD_DYN)["digest"],reports(OPT)["digest"])


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        evidence=[reports(q) for q in (FALLBACK,OPT,BAD,BAD_DYN)]
        for section in ("cost","dynamics","path"):
            print(section,json.dumps({r["digest"]:{"name":r["name"],**r[section]} for r in evidence},default=str,sort_keys=True))
        print("deadline",json.dumps([deadline(10,9),deadline(10,10),deadline(10,10,fallback=BAD)],sort_keys=True))
    else:
        unittest.main()
