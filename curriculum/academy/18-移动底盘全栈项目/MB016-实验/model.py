import json
from fractions import Fraction as Q
from pathlib import Path

def inspect(p,e,d,w,covered=True):
    if not covered or any(x is None for x in (p,e,d,w)) or any(x is None for x in (*p,*e)):
        return 'uncovered',None
    px,py=map(Q,p)
    ex,ey=map(Q,e)
    d,w=map(Q,(d,w))
    if ex*ex+ey*ey!=1 or d<0:
        return 'invalid',None
    vx,vy=-w*py,w*px
    forward=ex*vx+ey*vy
    lateral=-ey*vx+ex*vy
    if d==0:
        return ('zero_trail_incompatible' if lateral else 'zero_trail_undetermined'),None
    swivel=lateral/d
    rel=swivel-w
    return 'instantaneous_constraint',(forward,lateral,swivel,rel)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        s,v=inspect(*args)
        out[name]={'status':s,'values':None if v is None else list(map(str,v))}
    print(json.dumps({'cases':out,'real_motion_observed':False,'real_release':False},sort_keys=True))
if __name__=='__main__':
    main()
