#!/usr/bin/env python3
"""Three registered features from fully synthetic 2D data."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
import json

@dataclass(frozen=True)
class Point:
    x: F
    y: F
    error: F = F(1, 10)

@dataclass(frozen=True)
class Frame:
    left: Point
    right: Point
    upper: Point
    lower: Point
    reference: str
    plane_bound: bool

def band(center,radius):
    if radius<0: raise ValueError('negative uncertainty')
    return (center-radius,center+radius)

def compare_frames(neutral,current):
    if not neutral.plane_bound or not current.plane_bound or neutral.reference!=current.reference:
        return None
    a,b=neutral,current
    return {
      'left_out':band(b.left.x-a.left.x,a.left.error+b.left.error),
      'right_out':band(a.right.x-b.right.x,a.right.error+b.right.error),
      'left_up':band(b.left.y-a.left.y,a.left.error+b.left.error),
      'right_up':band(b.right.y-a.right.y,a.right.error+b.right.error),
      'gap':band(b.upper.y-b.lower.y,b.upper.error+b.lower.error)
    }

def check(b,lo,hi):
    if b is None:return 'unknown'
    if lo>hi or b[0]>b[1]: raise ValueError('invalid interval')
    if lo<=b[0] and b[1]<=hi: return 'compatible'
    if b[0]>hi or b[1]<lo: return 'contradicted'
    return 'unknown'

def cases():
    a=Frame(Point(10,0),Point(-10,0),Point(0,1),Point(0,0),'fixture-a',True)
    b=Frame(Point(12,1),Point(-12,1),Point(0,2),Point(0,0),'fixture-a',True)
    return a,{
       'bilateral':b,
       'one_sided_same_total':replace(b,left=Point(14,1),right=Point(-10,1)),
       'right_uncertain':replace(b,right=Point(F(-119,10),1,F(2,5))),
       'open_not_lifted':replace(a,upper=Point(0,2)),
       'wrong_reference':replace(b,reference='fixture-b'),
       'no_projection_bound':replace(b,plane_bound=False)}
if __name__=='__main__':
    a,frames=cases()
    values={}
    for k,frame in frames.items():
        f=compare_frames(a,frame)
        values[k]={'bands':f,'right_out':check(f and f['right_out'],F(17,10),F(23,10))}
    print(json.dumps(values,default=str,sort_keys=True,indent=2))
