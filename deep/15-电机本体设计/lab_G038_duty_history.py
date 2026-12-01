"""Two deterministic synthetic load histories, no physical qualification."""
from dataclasses import dataclass
from math import exp, isclose

RTH=2.
TAU=3.
DEMO_LIMIT=7.5


@dataclass(frozen=True)
class Segment:
    seconds: float
    loss: float
    output_torque: float
    output_speed: float


HIGH=Segment(1.,8.,2.,3.)
LOW=Segment(3.,1.,-.5,2.)
SPACED=(HIGH,LOW,HIGH,LOW)
CLUMPED=(Segment(2.,8.,2.,3.),Segment(6.,1.,-.5,2.))


def budget(cycle):
    total=sum(s.seconds for s in cycle)
    if total<=0 or any(s.seconds<=0 or s.loss<0 for s in cycle):
        raise ValueError("inert example requires positive durations and nonnegative loss")
    heat=sum(s.seconds*s.loss for s in cycle)
    work=sum(s.seconds*s.output_torque*s.output_speed for s in cycle)
    active=sum(s.seconds for s in cycle if s.loss==HIGH.loss)
    return total,heat,heat/total,work,active/total


def propagate(x,seg):
    q=exp(-seg.seconds/TAU)
    eq=RTH*seg.loss
    return eq+(x-eq)*q


def cycle_stats(cycle,initial):
    x=initial
    peak=x
    area=0.
    for s in cycle:
        q=exp(-s.seconds/TAU)
        eq=RTH*s.loss
        area+=eq*s.seconds+(x-eq)*TAU*(1-q)
        x=propagate(x,s)
        peak=max(peak,x) # each constant segment is monotonic in this scalar model
    return x,peak,area


def periodic(cycle):
    length,*_=budget(cycle)
    b=cycle_stats(cycle,0.)[0]
    a=exp(-length/TAU)
    initial=b/(1-a)
    end,peak,area=cycle_stats(cycle,initial)
    return initial,end,peak,area/length


def verify():
    assert budget(SPACED)==budget(CLUMPED)==(8.,22.,2.75,6.,.25)
    a=periodic(SPACED)
    b=periodic(CLUMPED)
    assert a[2]<DEMO_LIMIT<b[2]
    # Direct two-level peak expression, independent of cycle_stats.
    for high_seconds,low_seconds,ref in ((1,3,a),(2,6,b)):
        qh=exp(-high_seconds/TAU)
        ql=exp(-low_seconds/TAU)
        explicit=(RTH*HIGH.loss*(1-qh)+qh*RTH*LOW.loss*(1-ql))/(1-qh*ql)
        assert isclose(explicit,ref[2],abs_tol=1e-12)
    assert isclose(propagate(propagate(0.,HIGH),HIGH),
                   propagate(0.,CLUMPED[0]),abs_tol=1e-12)
    for cycle,(initial,end,peak,mean) in zip((SPACED,CLUMPED),(a,b)):
        assert isclose(initial,end,abs_tol=1e-12)
        assert isclose(mean,RTH*budget(cycle)[2],abs_tol=1e-12)
        x=0.
        first_peak=cycle_stats(cycle,x)[1]
        for _ in range(60):
            x=cycle_stats(cycle,x)[0]
        e,p,_=cycle_stats(cycle,x)
        assert isclose(x,initial,abs_tol=1e-12)
        assert isclose(p,peak,abs_tol=1e-12) and first_peak<peak
        assert isclose(periodic(cycle+cycle)[2],peak,abs_tol=1e-12)
    assert all(s.loss>=0 for s in SPACED)
    assert propagate(8,Segment(3,0,0,0))<8
    return a,b


if __name__=="__main__":
    a,b=verify()
    print("PASS: hand duty/energy, independent long iteration, periodic heat balance, matched-sequence contrast")
    print("seconds, loss energy, mean loss, signed output work, high-duty:",budget(SPACED))
    for label,cyc,res in (("spaced",SPACED,a),("clumped",CLUMPED,b)):
        x,end,peak,mean=res
        print(label,"cold first peak",f"{cycle_stats(cyc,0.)[1]:.8f}",
              "periodic start/peak/mean",*[f"{v:.8f}" for v in (x,peak,mean)])
    print("TEACHING ONLY: synthetic loss, thermal threshold and periods; no model/user hardware ratings.")
