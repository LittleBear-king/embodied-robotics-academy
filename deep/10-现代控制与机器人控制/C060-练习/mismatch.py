"""Synthetic discrete nonlinear benchmark; no hardware or deployment."""
from dataclasses import dataclass
import math
import sys
import unittest

DT=.25
REF=.12
CAP=.5
DIST=.3
K=1.2
N=60


@dataclass(frozen=True)
class Row:
    x: float
    u: float
    nxt: float
    residual: float
    certificate: bool


def f0(x):
    return -x**3


def step(x,u,theta,d):
    return x+DT*(f0(x)+theta*x+u+d)


def propose(mode,x,estimate,cap=CAP,cert_bound=DIST):
    raw=-f0(x)-K*(x-REF)
    if mode=="estimate":
        raw-=estimate
    elif mode not in ("nominal","guard"):
        raise ValueError("unknown policy")
    low=-cap
    if mode=="guard":
        if x<0 or x>.8:
            return None
        low=max(low,-x/DT-f0(x)+cert_bound)
    return None if low>cap else min(cap,max(low,raw))


def replay(mode,theta,ds,*,start=.35,cap=CAP):
    x=start
    estimate=0.
    rows=[]
    for disturbance in ds:
        u=propose(mode,x,estimate,cap)
        if u is None:
            return rows,"NO_CANDIDATE"
        nxt=step(x,u,theta,disturbance)
        residual=(nxt-x)/DT-f0(x)-u
        rows.append(Row(x,u,nxt,residual,mode=="guard"
                        and 0<=theta<=.5 and abs(disturbance)<=DIST))
        if mode=="estimate":
            estimate=.5*estimate+.5*residual
        x=nxt
    return rows,"COMPLETE"


def scenarios():
    return {
        "nominal":(0.,[0.]*N),
        "held_load":(.4,[-.25]*N),
        "step_load":(0.,[0.]*20+[-.30]*15+[0.]*25),
        "outside_load":(0.,[-.45]*N),
    }


def metrics(rows):
    if not rows:
        return None
    tail=rows[-10:]
    return (min(r.nxt for r in rows),max(abs(r.u) for r in rows),
            math.fsum(abs(r.nxt-REF) for r in tail)/len(tail))


class Evidence(unittest.TestCase):
    def test_same_nominal_when_no_filter_intervention(self):
        p=scenarios()["nominal"]
        traces=[replay(m,*p)[0] for m in ("nominal","estimate","guard")]
        for a,b,c in zip(*traces,strict=True):
            self.assertAlmostEqual(a.nxt,b.nxt,places=13)
            self.assertAlmostEqual(a.nxt,c.nxt,places=13)

    def test_held_load_equilibrium_and_no_inflated_compliance(self):
        p=scenarios()["held_load"]
        nominal=replay("nominal",*p)[0]
        observed=replay("estimate",*p)[0]
        guarded=replay("guard",*p)[0]
        # Independent inner nominal steady equation: (-K+theta)*x+K*r+d=0.
        self.assertAlmostEqual(nominal[-1].nxt,(K*REF-.25)/(K-.4),places=5)
        self.assertAlmostEqual(observed[-1].nxt,REF,places=5)
        self.assertGreaterEqual(metrics(guarded)[0],-1e-14)
        self.assertLess(metrics(nominal)[0],0)

    def test_step_has_latency_and_guard_keeps_nonnegative_in_scope(self):
        p=scenarios()["step_load"]
        a=replay("nominal",*p)[0]
        b=replay("estimate",*p)[0]
        g=replay("guard",*p)[0]
        self.assertAlmostEqual(a[20].u,b[20].u,places=13)
        self.assertNotAlmostEqual(a[21].u,b[21].u)
        self.assertLess(metrics(a)[0],0)
        self.assertGreaterEqual(metrics(g)[0],-1e-14)

    def test_disturbance_scope_and_empty_hard_set(self):
        _,state=replay("guard",0.,[-.3],start=0.,cap=.1)
        self.assertEqual(state,"NO_CANDIDATE")
        rows,_=replay("guard",*scenarios()["outside_load"])
        self.assertFalse(any(row.certificate for row in rows))
        self.assertLess(min(row.nxt for row in rows),0)

    def test_robust_lower_bound_on_grid_at_two_endpoint_pairs(self):
        for x in (0.,.005,.05,.1,.4):
            u=propose("guard",x,0)
            self.assertIsNotNone(u)
            for theta in (0.,.5):
                for d in (-DIST,DIST):
                    self.assertGreaterEqual(step(x,u,theta,d),-1e-14)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for name,p in scenarios().items():
            for mode in ("nominal","estimate","guard"):
                rows,status=replay(mode,*p)
                print(name,mode,status,len(rows),metrics(rows))
    else:
        unittest.main()
