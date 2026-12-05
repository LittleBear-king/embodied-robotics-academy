"""Paper rays and one hidden coordinate. No robot model, hardware, or services."""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json

SCENE = "paper-scene-1"
TARGET = Fraction(5,2)
SAMPLES = (0,2,4,6,8)

@dataclass(frozen=True)
class Trace:
    anonymous_id: str
    scene: str
    rows: tuple       # (time, height); x=time, y=0 by the paper contract
    rule: str = "linear"

def trace_digest(trace):
    canonical = (trace.anonymous_id,trace.scene,trace.rule,
                 tuple((t,str(z)) for t,z in trace.rows))
    return sha256(json.dumps(canonical,separators=(",", ":")).encode("utf-8")).hexdigest()

def check_trace(trace):
    rows = trace.rows
    if (not trace.anonymous_id or trace.rule!="linear" or len(rows)<2
        or rows[0][0]!=0 or rows[-1][0]!=8
        or any(type(t) is not int or type(z) not in (int,Fraction) or not 0<=z<=4 for t,z in rows)
        or any(b[0]<=a[0] for a,b in zip(rows,rows[1:]))):
        raise ValueError("outside paper trace contract")

def picture(trace):
    check_trace(trace)
    return tuple((t,t,0) for t in SAMPLES)

def measure(trace):
    check_trace(trace)
    points=[]
    for (a,za),(b,zb) in zip(trace.rows,trace.rows[1:]):
        l,r=max(a,3),min(b,5)
        if l<=r:
            for t in (l,r):
                z=za+Fraction(t-a,b-a)*(zb-za)
                points.append((z,t))
    return min(points)

def review(anonymous_id, public_picture, manifest_hash, evidence=None):
    if evidence is None:
        return "unknown",None
    try:
        if (evidence.anonymous_id!=anonymous_id or evidence.scene!=SCENE
            or picture(evidence)!=public_picture or trace_digest(evidence)!=manifest_hash):
            return "unknown",None
    except (AttributeError,ValueError,TypeError):
        return "unknown",None
    z,t=measure(evidence)
    return ("pass" if z>=TARGET else "fail"),(z,t)

CASES = (Trace("R17",SCENE,tuple(zip(SAMPLES,(3,3,3,3,3)))),
         Trace("K49",SCENE,tuple(zip(SAMPLES,(3,3,1,3,3)))))

if __name__=="__main__":
    print("view only")
    for t in CASES:
        print(t.anonymous_id,picture(t),review(t.anonymous_id,picture(t),trace_digest(t)))
    print("with bound proof")
    for t in CASES:
        print(t.anonymous_id,review(t.anonymous_id,picture(t),trace_digest(t),t))
