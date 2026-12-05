from fractions import Fraction as F
import json
from pathlib import Path

def convert(left, right, track, point=(0,0)):
    left,right,track,a,b=map(F,(left,right,track,*point))
    if track <= 0:
        raise ValueError("positive track required")
    v,w=(left+right)/2,(right-left)/track
    return (v,F(0),w),(v-w*b,w*a,w)

def inverse(v, w, track):
    v,w,track=map(F,(v,w,track))
    if track <= 0:
        raise ValueError("positive track required")
    return v-w*track/2,v+w*track/2

def box(left, right, track):
    lo,hi=map(F,left)
    rlo,rhi=map(F,right)
    track=F(track)
    if lo>hi or rlo>rhi or track<=0:
        raise ValueError("invalid box")
    return ((lo+rlo)/2,(hi+rhi)/2),((rlo-hi)/track,(rhi-lo)/track)

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for k,left,right,b,point in book['wheels']:
        mid, shifted=convert(left,right,b,point)
        out[k]=['mid',*map(str,mid),'point',*map(str,shifted)]
    for k,left,right,b in book['boxes']:
        out[k]=[list(map(str,row)) for row in box(left,right,b)]
    print(json.dumps(out, sort_keys=True,separators=(',',':')))
