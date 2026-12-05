import json
from fractions import Fraction as F
from pathlib import Path

def scan(s,y,mu_r,mu_l,cap_r,cap_l,covered=True):
    if not covered or any(v is None for v in (s,y,mu_r,mu_l,cap_r,cap_l)):
        return 'uncovered',None
    s,y,mu_r,mu_l,cap_r,cap_l=map(F,(s,y,mu_r,mu_l,cap_r,cap_l))
    if not (0<=s<=14) or min(mu_r,mu_l,cap_r,cap_l)<0:
        return 'outside_scope',None
    nc=(80+20*s)/6
    total=60-nc
    nr,nl=(total-30*y)/2,(total+30*y)/2
    if min(nr,nl,nc)<0:
        return 'nonphysical_support',None
    if min(nr,nl,nc)==0:
        return 'support_boundary',None
    right=min(mu_r*nr,cap_r)
    left=min(mu_l*nl,cap_l)
    return 'bounded',(nr,nl,nc,right,left,right+left,2*min(right,left))

def main():
    inputs=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,row in inputs.items():
        key,value=scan(*row)
        out[name]={'state':key,'values':None if value is None else list(map(str,value))}
    print(json.dumps({'virtual_tables':out,'actual_base_measured':False,'real_equipment_release':False},sort_keys=True))
if __name__=='__main__':
    main()
