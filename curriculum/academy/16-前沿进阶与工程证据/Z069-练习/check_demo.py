from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def independent_geometric():
    for a,b,k,y,u,v,w in product(range(1,5),range(4),range(-2,3),range(-3,4),
                                  range(-1,2),range(-1,2),range(-1,2)):
        z=Q(k,2)
        # Use symmetric/antisymmetric components and exact one-step polarization.
        base=z*z+y*y-b*b
        left=base+2*a*z
        right=base-2*a*z
        def central(radial, delta):
            hi=sum((p+q)**2 for p,q in zip(radial,delta))
            lo=sum((p-q)**2 for p,q in zip(radial,delta))
            return (hi-lo)/2
        yield left,right,central((a+z,Q(y)),(u,v)),central((z-a,Q(y)),(u-w,v)), 8*a*y, (1 if y>0 else -1 if y<0 else 0)


def independent_affine():
    for eps,p,q,k in product((Q(1),Q(1,8),Q(1,1024)),range(-5,6),range(-5,6),(1,1000)):
        out1=Q(p,16)
        out2=Q(k*q,16)*eps
        displacement=Q(max(abs(p),abs(q)),16)
        yield out1,out2,out1,Q(q,16)*eps,displacement,displacement


def encoding(it):
    lines=[";".join(map(str,row)) for row in it]
    return len(lines),sha256(("\n".join(lines)+"\n").encode()).hexdigest()


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    g,gs=encoding(independent_geometric())
    a,az=encoding(independent_affine())
    expected={
        "schema":"Z069-paper-v1",
        "position":{"upper":["0","0"],"lower":["0","0"],"mid":["-16","-16"],"off":["33/16","33/16"]},
        "velocity":["0","0"],"tangent_step":["25/4096","25/4096"],
        "still_velocity":["0","0"],"drift":["9","9"],
        "geometry_count":g,"geometry_digest":gs,"affine_count":a,"affine_digest":az,
        "near_tangent":["-1/10000","1/100","1/50"],
        "tiny_scaled_row":["1/4096","1/4","125/512"],
        "normalized_peak":["4/5","6/5","6/5","1/5"],
        "freshness":["missing","stale","joined_same_state"],
    }
    if got!=expected:
        raise SystemExit("独立核验失败: " + ",".join(sorted(k for k in got.keys() | expected.keys()
                         if k not in got or k not in expected or got[k] != expected[k])))
    print(f"PASS geometry={g} affine={a} separate algebra and fixed manual cases")


if __name__=="__main__":
    main()
