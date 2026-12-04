#!/usr/bin/env python3
"""Exact 2x2 toy mapping; no hardware or motion means."""
from fractions import Fraction as F
import json

M=((F(1,2),F(1,2)),(F(1,2),F(-1,2)))
SINGULAR=((F(1),F(1)),(F(2),F(2)))
NEAR=((F(1),F(1)),(F(1),F(101,100)))

def apply(a,u):
    return tuple(sum(t*v for t,v in zip(row,u,strict=True)) for row in a)

def determinant(a):
    return a[0][0]*a[1][1]-a[0][1]*a[1][0]

def inverse(a):
    (p,q),(r,s)=a
    d=determinant(a)
    if d==0:return None
    return ((s/d,-q/d),(-r/d,p/d))

def norm_inf(a):
    return max(sum(abs(x) for x in row) for row in a)

def solve(a,target,limit,cond_max=F(20)):
    inv=inverse(a)
    if inv is None:return {'state':'singular'}
    condition=norm_inf(a)*norm_inf(inv)
    if condition>cond_max:return {'state':'ill_conditioned','condition':condition}
    u=apply(inv,target)
    if max(abs(v) for v in u)>limit:return {'state':'out_of_bounds','condition':condition}
    return {'state':'paper_candidate','drive':u,'condition':condition}

def fixture():
    return {'same_drive':apply(M,(2,2)),
      'opposed_drive':apply(M,(2,-2)),
      'flipped_install':apply(M,(2,-2)),
      'target_pitch':solve(M,(2,0),3),
      'joint_limit':solve(M,(3,3),3),
      'singular':solve(SINGULAR,(2,0),3),
      'near':solve(NEAR,(2,0),3)}
if __name__=='__main__':
    print(json.dumps(fixture(),default=str,sort_keys=True,indent=2))
