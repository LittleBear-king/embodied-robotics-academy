import json
from fractions import Fraction as Q
from pathlib import Path

def loadline(wheel,ratio,ke,r,bus,drop,icap,load,covered=True):
    if not covered or any(v is None for v in (wheel,ratio,ke,r,bus,drop,icap,load)):
        return 'uncovered',None
    wheel,ratio,ke,r,bus,drop,icap,load=map(Q,(wheel,ratio,ke,r,bus,drop,icap,load))
    if wheel<0 or min(ratio,ke,r)<=0 or min(drop,icap,load)<0 or bus<drop:
        return 'invalid_contract',None
    motor=wheel*ratio
    emf=ke*motor
    budget=bus-drop
    required=emf+r*load
    voltmargin=budget-required
    if emf>budget:
        return 'outside_positive_branch',(motor,emf,budget,required,voltmargin,None,None,False)
    ilim=(budget-emf)/r
    effective=min(icap,ilim)
    good=load<=effective
    code=('only_zero_at_voltage' if emf==budget else 'paper_load_covered' if good else 'paper_load_exceeds')
    return code,(motor,emf,budget,required,voltmargin,ilim,effective,good)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for name,args in data.items():
        s,p=loadline(*args)
        out[name]={'status':s,'values':None if p is None else [v if v is None or type(v) is bool else str(v) for v in p]}
    print(json.dumps({'cards':out,'real_hardware_used':False,'real_supply_established':False},sort_keys=True))
if __name__=='__main__':
    main()
