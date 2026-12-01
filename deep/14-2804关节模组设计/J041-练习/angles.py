"""Synthetic signal-role and wrapped/multiturn witness, no sensing or device access."""
from dataclasses import dataclass
from fractions import Fraction as Q

MOD=4096
POLE_PAIRS=7
RATIO=Q(4)
MOTOR_TRUTH=(0,512,1536,2560,3584,4608,4096,3584)
OUTPUT_TRUTH=(0,128,380,636,892,1148,1028,900)


@dataclass(frozen=True)
class Raw:
    port: str
    clock: str
    session: str
    t_ms: int
    count: int


@dataclass(frozen=True)
class Axis:
    port: str
    zero_count: int
    sign: int
    modulus: int


M_AXIS=Axis("motor",100,1,MOD)
O_AXIS=Axis("output",330,-1,MOD)


def traces(truth,axis):
    return tuple(Raw(axis.port,"paper-clock","paper-run",i*20,
                     (axis.zero_count+axis.sign*k)%axis.modulus)
                 for i,k in enumerate(truth))


def decode(samples,axis,anchor_ticks,bound_ticks_per_ms):
    if not samples or axis.sign not in (-1,1) or axis.modulus<=1 or bound_ticks_per_ms<=0:
        raise ValueError("cannot identify signed motion")
    n=axis.modulus
    tags={(x.port,x.clock,x.session) for x in samples}
    if tags!={(axis.port,"paper-clock","paper-run")} or any(not 0<=x.count<n for x in samples):
        raise ValueError("mixed port/reference, clock or raw range")
    if samples[0].count!=(axis.zero_count+axis.sign*anchor_ticks)%n:
        raise ValueError("anchor contradicts initial residue")
    path=[Q(anchor_ticks)]
    for prev,cur in zip(samples,samples[1:]):
        bound=Q(bound_ticks_per_ms)*(cur.t_ms-prev.t_ms)
        if not 0<bound<Q(n,2):
            raise ValueError("lack of step bound below half-turn")
        increment=((cur.count-prev.count+Q(n,2))%n)-Q(n,2)
        if abs(increment)>bound:
            raise ValueError("reported increment contradicts bound")
        path.append(path[-1]+axis.sign*increment)
    return tuple(x/n for x in path)


def electrical_turn(mechanical_turn,poles=POLE_PAIRS,phase=Q(1,32)):
    if type(poles) is not int or poles<=0:
        raise ValueError("pole pair count must be a positive integer")
    return (poles*Q(mechanical_turn)+Q(phase))%1


def pair(m,o):
    if [(r.clock,r.session,r.t_ms) for r in m] != [(r.clock,r.session,r.t_ms) for r in o]:
        raise ValueError("teaching fixture requires prealigned common sample times")
    qm=decode(m,M_AXIS,0,60)
    qo=decode(o,O_AXIS,0,60)
    return tuple((r.t_ms,x,y,electrical_turn(x),y-x/RATIO)
                 for r,x,y in zip(m,qm,qo))


if __name__=="__main__":
    print("SYNTHETIC | ms, motor turns, output turns, electric turn phase, output residual turns")
    for row in pair(traces(MOTOR_TRUTH,M_AXIS),traces(OUTPUT_TRUTH,O_AXIS)):
        print(row)
