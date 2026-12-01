"""Offline two-support mode replay with explicit failure certificates."""
from dataclasses import dataclass
import sys
import unittest

X=(-.2,.2)
HEIGHT=.4
TOL=1e-10


@dataclass(frozen=True)
class Sample:
    tick:int
    eligible:tuple=(0,1)
    x:float=0.
    normal:float=50.
    tangent:float=0.
    moment:float=0.
    cap:tuple=(40.,40.)
    mu:tuple=(.5,.5)
    actuator:float=12.


def model(sample,mode):
    s=sample
    if any(i not in s.eligible for i in mode):
        return "contact_unavailable",None
    if s.normal<0 or s.normal>sum(s.cap[i] for i in mode)+TOL:
        return "normal_capacity",None
    if s.normal<=0:
        return "no_loaded_support",None
    reference=s.x+(s.moment-HEIGHT*s.tangent)/s.normal
    if not mode or reference<X[mode[0]]-TOL or reference>X[mode[-1]]+TOL:
        return "moment_support",None
    if len(mode)==1:
        n=tuple(s.normal if i in mode else 0. for i in (0,1))
    else:
        rn=s.normal*(reference-X[0])/(X[1]-X[0])
        n=(s.normal-rn,rn)
    if any(a>b+TOL for a,b in zip(n,s.cap)):
        return "normal_capacity",None
    friction=tuple(m*x for m,x in zip(s.mu,n))
    total=sum(friction)
    if abs(s.tangent)>total+TOL:
        return "friction",None
    if abs(s.tangent)>s.actuator+TOL:
        return "actuator",None
    f=tuple(s.tangent*l/total if total>TOL else 0. for l in friction)
    return "valid",tuple(zip(f,n))


def physical_residual(s,forces):
    return (sum(t for t,n in forces)-s.tangent,
            sum(n for t,n in forces)-s.normal,
            sum((x-s.x)*n+HEIGHT*t for x,(t,n) in zip(X,forces))-s.moment)


class Replay:
    def __init__(self,committed=(0,1)):
        self.committed=committed
        self.last_tick=-1

    def update(self,s):
        if s.tick<=self.last_tick:
            return "stale_sample",None,()
        self.last_tick=s.tick
        plan=dict.fromkeys((self.committed,(0,1),(0,),(1,),()))
        trials=[]
        for mode in plan:
            result,forces=model(s,mode)
            if result=="valid" and max(map(abs,physical_residual(s,forces)))>TOL:
                result="residual_failed"
            trials.append((mode,result))
            if result=="valid":
                event="retained" if mode==self.committed else "switched"
                self.committed=mode
                return event,(mode,forces),tuple(trials)
        return "no_valid_candidate",None,tuple(trials)


class Evidence(unittest.TestCase):
    def test_lazy_retains_valid_and_then_forced_switch_with_new_contact_evidence(self):
        r=Replay((0,))
        warm=Sample(0,x=-.2,cap=(60.,40.))
        status,res,tr=r.update(warm)
        self.assertEqual((status,res[0],tr),("retained",(0,),(((0,),"valid"),)))
        next_sample=Sample(1)
        status,res,tr=r.update(next_sample)
        self.assertEqual((status,res[0]),("switched",(0,1)))
        self.assertEqual(tr,(((0,),"normal_capacity"),((0,1),"valid")))
        self.assertEqual(physical_residual(next_sample,res[1]),(0.,0.,0.))
        leave=Sample(2,eligible=(0,),x=-.2,cap=(60.,40.))
        status,res,tr=r.update(leave)
        self.assertEqual((status,res[0]),("switched",(0,)))
        self.assertEqual(tr[0],((0,1),"contact_unavailable"))

    def test_independent_four_rejection_certificates(self):
        cases=((Sample(0,normal=90.),"normal_capacity"),
               (Sample(1,x=.25),"moment_support"),
               (Sample(2,tangent=10.,mu=(.1,.1)),"friction"),
               (Sample(3,tangent=15.),"actuator"))
        for s,reason in cases:
            self.assertEqual(model(s,(0,1)),(reason,None))
            r=Replay()
            self.assertEqual(r.update(s)[0],"no_valid_candidate")

    def test_deleting_moment_creates_false_feasible_load(self):
        s=Sample(0,x=.25)
        fake=((0.,25.),(0.,25.))
        rt,rn,rm=physical_residual(s,fake)
        self.assertEqual((rt,rn),(0.,0.))
        self.assertAlmostEqual(rm,-12.5)
        self.assertEqual(model(s,(0,1))[0],"moment_support")

    def test_failure_and_replay_never_publish_old_candidate(self):
        r=Replay()
        self.assertEqual(r.update(Sample(0))[0],"retained")
        self.assertEqual(r.update(Sample(1,eligible=()))[:2],("no_valid_candidate",None))
        self.assertEqual(r.update(Sample(0)),("stale_sample",None,()))

    def test_valid_explicit_force_split_independent_of_solver(self):
        s=Sample(0,tangent=10.)
        reason,forces=model(s,(0,1))
        self.assertEqual(reason,"valid")
        for a,b in zip(forces,((7.,35.),(3.,15.))):
            self.assertAlmostEqual(a[0],b[0])
            self.assertAlmostEqual(a[1],b[1])
        self.assertLess(max(map(abs,physical_residual(s,((7.,35.),(3.,15.))))),TOL)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        r=Replay()
        for s in (Sample(0),Sample(1,normal=90.),Sample(2,x=.25),
                  Sample(3,tangent=10.,mu=(.1,.1)),Sample(4,tangent=15.),
                  Sample(5,eligible=(0,),x=-.2,cap=(60.,40.))):
            print(s.tick,r.update(s))
    else:
        unittest.main()
