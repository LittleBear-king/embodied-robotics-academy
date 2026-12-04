"""Synthetic static greenhouse positions, exact integer millimetres."""
import json
from statistics import mean
R={
 'east': ((1,0,0),(0,1,0),(0,0,1)),
 'north': ((0,-1,0),(1,0,0),(0,0,1)),
 'west': ((-1,0,0),(0,-1,0),(0,0,1)),
 'raised': ((0,0,-1),(0,1,0),(1,0,0)),
}
P=(600,800,500)
L=(-50,40,90)
def vec(v):
    if len(v)!=3 or any(type(i) is not int for i in v): raise ValueError("expected integer mm triple")
    return v
def rotate(l,pose):
    vec(l)
    if pose not in R: raise ValueError("unknown synthetic pose")
    return tuple(sum(i*j for i,j in zip(row,l)) for row in R[pose])
def shift(p,l,pose,sign):
    return tuple(i+sign*j for i,j in zip(vec(p),rotate(l,pose)))
def probe(reference,offset,pose): return shift(reference,offset,pose,1)
def reference(probe_position,offset,pose): return shift(probe_position,offset,pose,-1)
def average(points):
    if not points: raise ValueError("no observations")
    return tuple(mean(vec(p)[i] for p in points) for i in range(3))
def demo():
    actual={k:probe(P,L,k) for k in R}
    frozen={k:probe(P,L,'east') for k in R}
    return {"truth_probe_mm": actual,
            "frozen_minus_truth_mm":{k:tuple(a-b for a,b in zip(frozen[k],actual[k])) for k in R},
            "opposite_horizontal_mean_mm":average([actual['east'],actual['west']])}
if __name__=='__main__': print(json.dumps(demo(),indent=2))
