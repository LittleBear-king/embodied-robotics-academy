"""Exact integer mirror fixture; no simulator, real calibration or device I/O."""
from dataclasses import dataclass, replace
from itertools import product
import json
import sys
import unittest

VERSION="paper-body-mirror-v1"
POSE="pose-Rz90-demo"
ORIGIN=(10,20,30)
FEET={"L":"R","R":"L"}
CAL={"L":(100,1),"R":(120,-1)}

@dataclass(frozen=True)
class Point:
    foot: str
    xyz: tuple
    frame: str="body"
    pose: str=POSE
    version: str=VERSION

def triple(v):
    if type(v) is not tuple or len(v)!=3 or any(type(i) is not int for i in v):
        raise ValueError("integer-vector")
    return v

def polar(v):
    x,y,z=triple(v)
    return x,-y,z

def axial(v):
    x,y,z=triple(v)
    return -x,y,-z

def rotation(v):
    x,y,z=triple(v)
    return -y,x,z

def world(p):
    check(p,"body")
    return replace(p,xyz=tuple(x+y for x,y in zip(rotation(p.xyz),ORIGIN)),frame="world")

def check(p,frame):
    if p.foot not in FEET or (p.frame,p.pose,p.version)!=(frame,POSE,VERSION):
        raise ValueError("frame-or-identity")
    triple(p.xyz)

def mirrored(p):
    check(p,"body")
    return replace(p,foot=FEET[p.foot],xyz=polar(p.xyz))

def shifted(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(u,v):
    a,b,c=triple(u); x,y,z=triple(v)
    return b*z-c*y,c*x-a*z,a*y-b*x

def dot(u,v):
    return sum(x*y for x,y in zip(triple(u),triple(v)))

def raw_to_yaw(foot,raw):
    if foot not in CAL or type(raw) is not int:
        raise ValueError("encoder")
    zero,sign=CAL[foot]
    return sign*(raw-zero)

def mirrored_yaw_raw(foot,raw):
    q=raw_to_yaw(foot,raw)
    side=FEET[foot]
    zero,sign=CAL[side]
    return side,zero+sign*(-q)

def report():
    p=Point("L",(3,4,-2))
    body_mirror=mirrored(p)
    r,f=(2,3,4),(1,2,5)
    side,raw=mirrored_yaw_raw("L",107)
    return dict(contract=VERSION,position_unit="mm",force_unit="N",
          moment_unit="N*mm",encoder_unit="synthetic-ticks",original_world=world(p).xyz,
          mirrored_body=body_mirror.xyz,mirrored_world=world(body_mirror).xyz,
          wrong_world_y_negation=polar(world(p).xyz),moment=cross(r,f),
          mirrored_moment=cross(polar(r),polar(f)),
          encoder=dict(source=["L",107,raw_to_yaw("L",107)],
                       mirrored=[side,raw,raw_to_yaw(side,raw)]))

class Verify(unittest.TestCase):
    def test_fixed(self):
        d=report()
        self.assertEqual(d["original_world"],(6,23,28))
        self.assertEqual(d["mirrored_body"],(3,-4,-2))
        self.assertEqual(d["mirrored_world"],(14,23,28))
        self.assertEqual(d["wrong_world_y_negation"],(6,-23,28))
        self.assertEqual(d["moment"],(7,-6,1))
        self.assertEqual(d["mirrored_moment"],(-7,-6,-1))
        self.assertEqual(d["encoder"]["mirrored"],["R",127,-7])

    def test_polar_and_axial_invariants(self):
        rows=list(product(range(-1,2),repeat=3))
        for a,b in product(rows,rows):
            self.assertEqual(dot(polar(a),polar(b)),dot(a,b))
            self.assertEqual(cross(polar(a),polar(b)),axial(cross(a,b)))
        self.assertEqual(len(rows)**2,729)

    def test_affine_world_witness(self):
        for x,y,z in product(range(-2,3),repeat=3):
            a=world(Point("L",(x,y,z)))
            b=world(mirrored(Point("L",(x,y,z))))
            self.assertEqual(b.xyz,(20-a.xyz[0],a.xyz[1],a.xyz[2]))
            self.assertEqual(shifted(b.xyz,a.xyz),(2*y,0,0))

    def test_involution_and_roles(self):
        for foot in FEET:
            for xyz in product(range(-1,2),repeat=3):
                p=Point(foot,xyz)
                other=mirrored(p)
                self.assertNotEqual(other.foot,foot)
                self.assertEqual(mirrored(other),p)

    def test_bad_context(self):
        p=Point("L",(3,4,-2))
        for bad in (replace(p,foot="unknown"),replace(p,pose="another"),
                    replace(p,version="future"),replace(p,xyz=(True,0,0)),world(p)):
            with self.assertRaises(ValueError):
                mirrored(bad)

    def test_calibration_round_trip(self):
        for foot in FEET:
            for value in range(95,126):
                side,raw=mirrored_yaw_raw(foot,value)
                self.assertEqual(raw_to_yaw(side,raw),-raw_to_yaw(foot,value))
                self.assertEqual(mirrored_yaw_raw(side,raw),(foot,value))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
