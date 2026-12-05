import json
from fractions import Fraction as Q
from pathlib import Path

def scale(v,k,dp=0):
    c,p=v
    return c*k,p+dp

def convert(speed,unit,at,stages,radius,forward=1,covered=True):
    if not covered or any(v is None for v in (speed,unit,at,stages,radius,forward)):
        return 'uncovered',None
    if not stages or at not in ('motor','wheel') or forward not in (-1,1):
        return 'invalid_contract',None
    speed,r=Q(speed),Q(radius)
    if r<=0:
        return 'invalid_contract',None
    ratio=Q(1)
    sign=1
    for drive,load,direction in stages:
        if any(v is None for v in (drive,load,direction)):
            return 'uncovered',None
        if drive<=0 or load<=0 or direction not in (-1,1):
            return 'invalid_contract',None
        ratio*=Q(load,drive)
        sign*=direction
    options={'rpm':(speed/60,0),'rps':(speed,0),'rad_s':(speed/2,-1),'pi_rad_s':(speed/2,0)}
    if unit not in options:
        return 'invalid_contract',None
    n=options[unit]
    if at=='motor':
        m,w=n,scale(n,sign/ratio)
    else:
        w,m=n,scale(n,sign*ratio)
    return 'synthetic_conversion',(ratio,sign,m,w,scale(w,2,1),scale(w,2*r*forward,1))

def clean(x):
    return list(map(clean,x)) if isinstance(x,tuple) else str(x)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for key,args in data.items():
        status,row=convert(*args)
        out[key]={'state':status,'values':None if row is None else clean(row)}
    print(json.dumps({'cases':out,'hardware_used':False,'motion_established':False},sort_keys=True))
if __name__=='__main__':
    main()
