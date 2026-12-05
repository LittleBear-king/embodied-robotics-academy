"""Independent paper-axis oracle; imports neither production runner nor golden report."""
import argparse
import json
from pathlib import Path

# Indexed coordinate axes and three additional witness vectors.
E = ((1,0,0),(0,1,0),(0,0,1))
PLUS = ((1,1,0),(1,0,1),(0,1,1))
W = E + PLUS
MASS_POINTS = [(1,(s,0,0)) for s in (-1,1)] + [(2,(0,s,0)) for s in (-2,2)] + [(3,(0,0,s)) for s in (-1,1)]

def xy_then_z(p):
    a,b,c=p
    return c,a,b

def z_then_x(p):
    a,b,c=p
    return -b,-c,a

def copy(p):
    return p

def distance_sum(mapping, d, axis):
    a,b,c=axis
    value=0
    for mass,p in MASS_POINTS:
        x,y,z=(q+k for q,k in zip(mapping(p),d))
        value += mass*((b*z-c*y)**2+(c*x-a*z)**2+(a*y-b*x)**2)
    return value

def matrix(mapping,d):
    a,b,c,ab,ac,bc=(distance_sum(mapping,d,u) for u in W)
    x,y,z=(ab-a-b)//2,(ac-a-c)//2,(bc-b-c)//2
    # Polarization has an exact integer result for integer coordinates.
    if (2*x,2*y,2*z) != (ab-a-b,ac-a-c,bc-b-c):
        raise ValueError("polarization parity")
    return [[a,x,y],[x,b,z],[y,z,c]]

def require(flag,label):
    if not flag:
        raise ValueError(label)

ZERO=(0,0,0)
MANUAL=(
 ("center",copy,ZERO,ZERO,48,30),
 ("xz_local",xy_then_z,(1,2,3),(3,1,2),384,184),
 ("zx_local",z_then_x,(1,2,3),(-2,-3,1),384,62),
 ("xz_world",xy_then_z,(2,3,1),(1,2,3),384,268),
 ("xz_reverse_offset",xy_then_z,(-1,-2,-3),(-3,-1,-2),384,184),
 ("xz_zero_offset",xy_then_z,ZERO,ZERO,48,40),
)
HEADER={"schema":"Z004-paper-placement-v1","length_unit":"mm","mass_unit":"g","tensor_unit":"g mm^2"}

def expected():
    data={"cases":[]}
    for k,f,l,w,tr,score in MANUAL:
        c=matrix(f,ZERO)
        t=matrix(f,w)
        require(f(l)==w,"offset mapping")
        require(sum(t[i][i] for i in range(3))==tr,"hand trace")
        require(distance_sum(f,w,W[3])==score,"hand witness")
        data["cases"].append(dict(name=k,mass=12,local_offset=list(l),world_offset=list(w),
                      centered=c,at_reference=t,trace=tr,witness_unscaled=score))
    data.update(HEADER)
    data["mutant_untransformed_offset"] = dict(matches_local=False,matches_world=True,witness_unscaled=268)
    return data

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    p=ap.parse_args().report
    # Canonical bytes ensure types, record shape, and field presence are checked too.
    wanted=json.dumps(expected(),indent=2,sort_keys=True)+"\n"
    require(p.read_bytes()==wanted.encode("utf-8"),"canonical paper oracle mismatch")
    print("Z004: six cards; hand witnesses and independent squared cross-products match")

if __name__=="__main__":
    main()
