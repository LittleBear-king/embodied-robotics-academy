from fractions import Fraction as F
from pathlib import Path
import json

def half(track):
    track=F(track)
    if track<=0: raise ValueError('positive full track required')
    return track/2

def arc(track, radius, omega):
    h=half(track)
    R,w=map(F,(radius,omega))
    if not w: raise ValueError('nonzero angular rate required for finite center')
    return (w*(R-h),w*(R+h))

def straight(track,speed):
    half(track)
    v=F(speed)
    if not v: raise ValueError('use stationary branch')
    return (v,v)

def infer(track,l,r):
    h=half(track)
    l,r=map(F,(l,r))
    v=(l+r)/2
    w=(r-l)/(2*h)
    if not w:
        return ('straight' if v else 'stationary',v,w,None,None)
    R=v/w
    a,b=abs(R-h),abs(R+h)
    inner='left' if a<b else 'right' if b<a else 'tie'
    return ('pivot' if not R else 'curve',v,w,R,inner)

def execute(track,kind,*xs):
    if kind=='arc': wheels=arc(track,*xs)
    elif kind=='straight': wheels=straight(track,*xs)
    elif kind=='stationary' and not xs:
        half(track)
        wheels=(F(0),F(0))
    else: raise ValueError('mode')
    return [None if v is None else str(v) for v in (*wheels,*infer(track,*wheels))]

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    print(json.dumps({k:execute(*row) for k,*row in cards},sort_keys=True,separators=(',',':')))
