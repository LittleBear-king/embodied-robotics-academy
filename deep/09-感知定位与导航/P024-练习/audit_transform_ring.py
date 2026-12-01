"""A three-frame SE(3) diagnostic with hand-tabulated independent witnesses."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import acos, degrees, sqrt
import argparse
import json


def mm(*xs):
    return tuple(F(x, 1000) for x in xs)


I = ((1,0,0),(0,1,0),(0,0,1))
R_Z = ((0,-1,0),(1,0,0),(0,0,1))
R_X = ((1,0,0),(0,0,-1),(0,1,0))
R_Y = ((0,0,1),(0,1,0),(-1,0,0))


def transposed(a):
    return tuple(zip(*a))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def matmul(a,b):
    return tuple(tuple(dot(row,col) for col in transposed(b)) for row in a)


def matvec(a,b):
    return tuple(dot(row,b) for row in a)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def neg(a):
    return tuple(-x for x in a)


def determinant(a):
    d,e,f=a
    return dot(d,(e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]))


@dataclass(frozen=True)
class Edge:
    dst: str
    src: str
    r: tuple
    t: tuple

    def valid(self):
        return matmul(transposed(self.r),self.r)==I and determinant(self.r)==1

    def apply(self, x):
        return add(matvec(self.r,x),self.t)

    def inverse(self):
        r=transposed(self.r)
        return Edge(self.src,self.dst,r,neg(matvec(r,self.t)))

    def __matmul__(self, right):
        if self.src!=right.dst:
            raise ValueError(f"frame mismatch: {self.src} != {right.dst}")
        return Edge(self.dst,right.src,matmul(self.r,right.r),self.apply(right.t))


# Edges are fixture inputs, not built by the ring auditor. The direct K <- C
# observation is hand-tabulated independently of the computed via-B chain.
B_C=Edge("B","C",R_Z,mm(130,-40,60))
K_B=Edge("K","B",R_X,mm(20,30,100))
K_C=Edge("K","C",((0,-1,0),(0,0,-1),(1,0,0)),mm(150,-30,60))

# Three additional physical target positions, as if measured independently on
# a locating jig: C is origin; K truth is not populated by algorithm output.
PROBES = [
    (mm(30,60,400),mm(90,-430,90)),
    (mm(-20,10,500),mm(140,-530,40)),
    (mm(80,-25,650),mm(175,-680,140)),
]
C_ORIGIN_B = mm(130,-40,60)
X_MARKER_B = mm(130,10,60)


def rotation_degrees(a):
    c=(sum(a[i][i] for i in range(3))-1)/2
    return degrees(acos(max(-1.,min(1.,c))))


def length_mm(t):
    return 1000*sqrt(float(dot(t,t)))


def cycle(bc,kb,kc):
    edges=(bc,kb,kc)
    if not all(x.valid() for x in edges):
        raise ValueError("rotation not right-handed orthonormal")
    return kc.inverse() @ kb @ bc


def scaled(e,gain):
    return Edge(e.dst,e.src,e.r,tuple(gain*x for x in e.t))


def relabeled_inverse(e):
    inv=e.inverse()
    return Edge(e.dst,e.src,inv.r,inv.t)


def audit(bc,kb,kc):
    ring=cycle(bc,kb,kc)
    path=kb @ bc
    wrong_target=[length_mm(add(path.apply(p),neg(q))) for p,q in PROBES]
    direct_target=[length_mm(add(kc.apply(p),neg(q))) for p,q in PROBES]
    inverse_residual=bc.inverse() @ bc
    return {
        "inverse_identity": inverse_residual.r==I and inverse_residual.t==mm(0,0,0),
        "ring_translation_mm":length_mm(ring.t),
        "ring_rotation_deg":rotation_degrees(ring.r),
        "ring_translation_signed_c_mm":[float(x*1000) for x in ring.t],
        "mount_origin_error_mm":length_mm(add(bc.apply(mm(0,0,0)),neg(C_ORIGIN_B))),
        "mount_marker_error_mm":length_mm(add(bc.apply(mm(50,0,0)),neg(X_MARKER_B))),
        "new_target_via_b_mm":wrong_target,
        "new_target_direct_mm":direct_target,
    }


def verify():
    bad_unit=scaled(B_C,1000)
    flip=relabeled_inverse(B_C)
    common_shift=mm(24,-30,18)
    lift=lambda e: Edge(e.dst,e.src,e.r,add(e.t,common_shift))
    cases={
        "nominal":audit(B_C,K_B,K_C),
        "one_mm_as_m":audit(bad_unit,K_B,K_C),
        "reversed_relabelled":audit(flip,K_B,K_C),
        "all_mm_as_m":audit(*(scaled(e,1000) for e in (B_C,K_B,K_C))),
        "common_k_datum_bias":audit(B_C,lift(K_B),lift(K_C)),
    }
    assert cases["nominal"]["ring_translation_mm"]==0
    assert cases["nominal"]["new_target_via_b_mm"]==[0,0,0]
    assert all(x["inverse_identity"] for x in cases.values())
    assert cases["one_mm_as_m"]["ring_translation_mm"]>100000
    assert cases["one_mm_as_m"]["mount_origin_error_mm"]>100000
    assert cases["reversed_relabelled"]["ring_rotation_deg"]==180
    assert cases["reversed_relabelled"]["mount_marker_error_mm"]>50
    assert cases["all_mm_as_m"]["ring_translation_mm"]==0
    assert min(cases["all_mm_as_m"]["new_target_via_b_mm"])>100000
    assert min(cases["all_mm_as_m"]["new_target_direct_mm"])>100000
    assert cases["common_k_datum_bias"]["ring_translation_mm"]==0
    assert abs(cases["common_k_datum_bias"]["new_target_direct_mm"][0]-sqrt(1800))<1e-12
    try:
        K_B @ B_C.inverse()
    except ValueError:
        frame_guard=True
    else:
        frame_guard=False
    assert frame_guard
    # Independent exact composition and non-naive inverse values.
    assert (K_B @ B_C)==K_C
    assert B_C.inverse().t==mm(40,130,-60)
    nonorth=Edge("B","C",((1,1,0),(0,1,0),(0,0,1)),mm(0,0,0))
    assert determinant(nonorth.r)==1 and not nonorth.valid()
    assert B_C.apply(mm(50,0,0))==X_MARKER_B
    assert cases["common_k_datum_bias"]["mount_origin_error_mm"]==0
    return {"cases":cases,"frame_guard":frame_guard}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    result=verify()
    if args.json:
        print(json.dumps(result,indent=2,allow_nan=False))
    else:
        print("PASS: exact inverse, independently tabulated targets, frame guard, unit/reversal/common errors")
        for k,v in result["cases"].items():
            print(k, "ring_mm",round(v["ring_translation_mm"],3),
                  "ring_deg",round(v["ring_rotation_deg"],3),
                  "target_mm",round(max(v["new_target_via_b_mm"]),3))
