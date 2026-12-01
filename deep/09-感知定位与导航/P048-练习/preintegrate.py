"""SO(2) synthetic preintegration, deterministic. No sensor access or graph solver."""
from dataclasses import dataclass
from math import cos, sin, isfinite, hypot
import argparse
import unittest

GRAVITY=(0.,-9.81)


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def times(a,k):
    return a[0]*k,a[1]*k


def rot(a,b):
    c,s=cos(a),sin(a)
    return c*b[0]-s*b[1],s*b[0]+c*b[1]


@dataclass(frozen=True)
class Event:
    source: str
    epoch: str
    begin_us: int
    end_us: int
    rate: float
    force: tuple


@dataclass(frozen=True)
class State:
    angle: float
    velocity: tuple
    position: tuple


@dataclass(frozen=True)
class Packet:
    source: str
    epoch: str
    start_us: int
    end_us: int
    bias_g: float
    bias_a: tuple
    scheme: str
    dtheta: float
    dv: tuple
    dp: tuple


def seconds(start,stop):
    return (stop-start)*1e-6


def fixture():
    knots=(0,170000,430000,540000,1000000)
    return tuple(Event("imu-demo","epoch-demo",a,b,w,f)
                 for a,b,w,f in zip(knots,knots[1:],(.3,-.7,1.4,.15),
                                    ((2.,8.),(1.,9.5),(-.4,10.),(3.,8.5))))


def check(events):
    if not events:
        raise ValueError("empty interval")
    prev=events[0].begin_us
    for e in events:
        if (e.source,e.epoch)!=(events[0].source,events[0].epoch):
            raise ValueError("mixed device or epoch")
        if type(e.begin_us) is not int or type(e.end_us) is not int or e.begin_us!=prev or e.end_us<=prev:
            raise ValueError("noncontiguous or nonpositive interval")
        if len(e.force)!=2 or not all(isfinite(v) for v in (e.rate,*e.force)):
            raise ValueError("invalid rate or specific force")
        prev=e.end_us


def integrate(events,bg,ba):
    events=tuple(events)
    check(events)
    if len(ba)!=2 or not all(isfinite(v) for v in (bg,*ba)):
        raise ValueError("invalid fixed biases")
    theta=0.
    dv=dp=(0.,0.)
    for e in events:
        h=seconds(e.begin_us,e.end_us)
        w=e.rate-bg
        f=add(e.force,times(ba,-1))
        a=rot(theta+.5*w*h,f)
        dp=add(dp,add(times(dv,h),times(a,.5*h*h)))
        dv=add(dv,times(a,h))
        theta+=w*h
    return Packet(events[0].source,events[0].epoch,events[0].begin_us,events[-1].end_us,
                  bg,tuple(ba),"SO2-midpoint-fixture-v1",theta,dv,dp)


def compose(a,b):
    if (a.source,a.epoch,a.bias_g,a.bias_a,a.scheme)!=(b.source,b.epoch,b.bias_g,b.bias_a,b.scheme) or a.end_us!=b.start_us:
        raise ValueError("incompatible segment identity, biases or boundary")
    t=seconds(b.start_us,b.end_us)
    v=add(a.dv,rot(a.dtheta,b.dv))
    p=add(a.dp,add(times(a.dv,t),rot(a.dtheta,b.dp)))
    return Packet(a.source,a.epoch,a.start_us,b.end_us,a.bias_g,a.bias_a,a.scheme,
                  a.dtheta+b.dtheta,v,p)


def apply(s,d,bg,ba,g=GRAVITY):
    if (d.bias_g,d.bias_a)!=(bg,tuple(ba)):
        raise ValueError("bias changed; recompute this fixture packet")
    t=seconds(d.start_us,d.end_us)
    return State(s.angle+d.dtheta,add(s.velocity,add(times(g,t),rot(s.angle,d.dv))),
                 add(s.position,add(times(s.velocity,t),add(times(g,.5*t*t),rot(s.angle,d.dp)))))


def direct(events,s,bg,ba,g=GRAVITY):
    events=tuple(events)
    check(events)
    a,(vx,vz),(px,pz)=s.angle,s.velocity,s.position
    for e in events:
        h=(e.end_us-e.begin_us)/1_000_000
        d=(e.rate-bg)*h
        ax,az=e.force[0]-ba[0],e.force[1]-ba[1]
        c=cos(a+.5*d); t=sin(a+.5*d)
        wx=c*ax-t*az+g[0]; wz=t*ax+c*az+g[1]
        px+=h*(vx+.5*h*wx); pz+=h*(vz+.5*h*wz)
        vx+=h*wx; vz+=h*wz
        a+=d
    return State(a,(vx,vz),(px,pz))


class Checks(unittest.TestCase):
    def close_state(self,a,b):
        for i,j in zip((a.angle,*a.velocity,*a.position),(b.angle,*b.velocity,*b.position)):
            self.assertAlmostEqual(i,j,places=12)

    def test_hand_constant_force_gravity(self):
        e=(Event("i","e",0,2000000,0.,(2.,9.81)),)
        d=integrate(e,0.,(0.,0.))
        s=State(0.,(1.,0.),(3.,5.))
        self.close_state(apply(s,d,0.,(0.,0.)),State(0.,(5.,0.),(9.,5.)))

    def test_matches_separate_world_replay_for_two_initial_states(self):
        e=fixture(); bg=.08; ba=(.25,-.13)
        d=integrate(e,bg,ba)
        for a in (State(.5,(1.,2.),(5.,-1.)),State(-2.1,(-1.,0.),(0.,4.))):
            self.close_state(apply(a,d,bg,ba),direct(e,a,bg,ba))

    def test_composition_cross_term_independent(self):
        e=fixture(); bg=.08; ba=(.25,-.13)
        a,b=(integrate(part,bg,ba) for part in (e[:2],e[2:]))
        init=State(0.,(0.,0.),(0.,0.))
        d=compose(a,b)
        self.close_state(apply(init,d,bg,ba),apply(apply(init,a,bg,ba),b,bg,ba))
        self.close_state(apply(init,d,bg,ba),direct(e,init,bg,ba))
        wrong=add(a.dp,rot(a.dtheta,b.dp))
        self.assertGreater(hypot(*(x-y for x,y in zip(wrong,d.dp))),1)

    def test_changed_bias_requires_reintegrate(self):
        e=fixture(); init=State(.5,(1.,2.),(5.,-1.))
        old=integrate(e,.08,(.25,-.13))
        with self.assertRaisesRegex(ValueError,"recompute"):
            apply(init,old,.32,(.1,.05))
        new=integrate(e,.32,(.1,.05))
        self.close_state(apply(init,new,.32,(.1,.05)),direct(e,init,.32,(.1,.05)))
        self.assertGreater(abs(new.dtheta-old.dtheta),.20)

    def test_refuse_gaps_and_epoch_and_segment_reuse(self):
        e=fixture()
        for bad in ((e[0],e[-1]),(e[1],e[0]),()):
            with self.assertRaises(ValueError):
                integrate(bad,0.,(0.,0.))
        d=integrate(e,0.,(0.,0.))
        with self.assertRaises(ValueError):
            compose(d,d)
        from dataclasses import replace
        with self.assertRaises(ValueError):
            integrate((e[0],replace(e[1],epoch="other")),0.,(0.,0.))

    def test_gravity_not_stored_in_packet(self):
        e=fixture(); s=State(.2,(0.,0.),(0.,0.))
        d=integrate(e,0.,(0.,0.))
        a=apply(s,d,0.,(0.,0.))
        b=apply(s,d,0.,(0.,0.),(0.,0.))
        self.assertAlmostEqual(b.velocity[1]-a.velocity[1],9.81)
        self.assertAlmostEqual(b.position[1]-a.position[1],4.905)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["preintegrate.py"],verbosity=2)
    else:
        e=fixture(); bg=.08; ba=(.25,-.13); s=State(.5,(1.,2.),(5.,-1.))
        d=integrate(e,bg,ba)
        print("packet",d)
        print("applied",apply(s,d,bg,ba))
        print("direct",direct(e,s,bg,ba))
        print("new bias",apply(s,integrate(e,.32,(.1,.05)),.32,(.1,.05)))
