import json
from fractions import Fraction as F
from pathlib import Path

def geometry(radius,height,sharp=True,planar=True,rigid=True,slow=True):
    if radius is None or height is None or not all(x is True for x in (sharp,planar,rigid,slow)):
        return 'uncovered',None
    r,h=F(radius),F(height)
    if r<=0 or h<0:
        return 'invalid',None
    if h==0:
        return 'flat_not_edge',None
    if h==r:
        return 'level_with_center_boundary',None
    if h>r:
        return 'face_before_corner',None
    arm_up=r-h
    arm_forward_squared=h*(2*r-h)
    return 'corner_geometry_only',(h/r,arm_up,arm_forward_squared,arm_forward_squared/arm_up**2)

def main():
    out={}
    for tag,args in json.loads(Path(__file__).with_name('cases.json').read_text()).items():
        key,values=geometry(*args)
        out[tag]={'status':key,'values':None if values is None else list(map(str,values))}
    print(json.dumps({'cards':out,'real_equipment_used':False,'passability_established':False},sort_keys=True))
if __name__=='__main__':
    main()
