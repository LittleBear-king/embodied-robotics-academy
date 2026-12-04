#!/usr/bin/env python3
"""Synthetic pinhole camera and a display reflection; no physical I/O."""
from fractions import Fraction as F
import json

R=((0,1,0),(0,0,-1),(-1,0,0))  # camera optical row axes in robot base
ORIGIN=(2,0,F(1,2))
W,H=641,481
CX,CY=F(320),F(240)

def det(m):
    a,b,c=m
    return (a[0]*(b[1]*c[2]-b[2]*c[1])
           -a[1]*(b[0]*c[2]-b[2]*c[0])
           +a[2]*(b[0]*c[1]-b[1]*c[0]))

def camera(p):
    v=tuple(x-c for x,c in zip(p,ORIGIN,strict=True))
    return tuple(sum(a*b for a,b in zip(row,v,strict=True)) for row in R)

def project(point, mirror=False):
    x,y,z=camera(point)
    if z<=0: raise ValueError('point behind camera or at optical center')
    u=CX+F(400*x,z)
    v=CY+F(400*y,z)
    if mirror: u=W-1-u
    return u,v

def unmirror(u):
    return W-1-u

def side_in_base(p):
    return 'robot_left' if p[1]>0 else 'robot_right' if p[1]<0 else 'midline'

def experiment():
    anchors={'A':(0,F(1,10),F(1,2)),'B':(0,F(-1,5),F(1,2)),
             'C':(0,0,F(3,5))}
    return {'rigid_det':det(R),'display_inverse_sign':det(((-1,0,0),(0,1,0),(0,0,1))),
            'observations':{n:{'robot':side_in_base(p),'raw':project(p),'mirror':project(p,True)}
                            for n,p in anchors.items()}}
if __name__=='__main__':
    print(json.dumps(experiment(),default=str,sort_keys=True,indent=2))
