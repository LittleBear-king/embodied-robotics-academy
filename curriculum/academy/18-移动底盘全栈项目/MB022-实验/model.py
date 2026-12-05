import json
from fractions import Fraction as Q
from pathlib import Path

def account(m,g,angle,c,r,n,v,a,state,covered=True):
    if not covered or any(x is None for x in (m,g,angle,c,r,n,v,a,state)) or any(x is None for x in angle):
        return 'uncovered',None
    m,g,c,r,v,a=map(Q,(m,g,c,r,v,a))
    s,k=map(Q,angle)
    if m<=0 or g<=0 or r<=0 or c<0 or s<0 or k<=0 or s*s+k*k!=1 or type(n) is not int or n<=0:
        return 'invalid_contract',None
    if state=='stopped' and v==0:
        return 'breakaway_unmodeled',None
    if v<=0 or not (state=='steady' and a==0 or state=='rolling_accel' and a>0):
        return 'outside_rolling_branch',None
    w=m*g
    fg=w*s
    normal=w*k
    fr=c*normal
    fa=m*a
    f=fg+fr+fa
    t=f*r
    return 'synthetic_demand',(normal,fg,fr,fa,f,t,t/n)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for k,args in data.items():
        label,row=account(*args)
        out[k]={'state':label,'values':None if row is None else list(map(str,row))}
    print(json.dumps({'cases':out,'real_supply_established':False,'real_operation':False},sort_keys=True))
if __name__=='__main__':
    main()
