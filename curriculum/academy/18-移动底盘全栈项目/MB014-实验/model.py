import json
from fractions import Fraction as F
from pathlib import Path

def interval(row):
    dlo,dhi,nlo,nhi=map(F,row)
    if not (0<dlo<=dhi and 0<nlo<=nhi):
        raise ValueError('expected positive ordered intervals')
    return dlo/nhi,dhi/nlo

def calibrate(left,right,keys,valid=True):
    if len(keys)!=2 or not all(keys) or keys[0]!=keys[1]:
        return 'scope_mismatch',None
    if not valid or any(r is None or any(v is None for v in r) for r in (left,right)):
        return 'uncovered',None
    try:
        llo,lhi=interval(left)
        rlo,rhi=interval(right)
    except (ValueError,ZeroDivisionError):
        return 'invalid_interval',None
    delta=rlo-lhi,rhi-llo
    dlo,dhi=delta
    label=('right_greater' if dlo>0 else 'left_greater' if dhi<0 else
           'equal_exact' if dlo==dhi==0 else 'zero_possible')
    return label,((llo,lhi),(rlo,rhi),delta,(rlo/lhi,rhi/llo))

def main():
    inp=json.loads(Path(__file__).with_name('cases.json').read_text())
    result={}
    for k,v in inp.items():
        status, a=calibrate(*v)
        result[k]={'status':status,'table':None if a is None else [list(map(str,x)) for x in a]}
    print(json.dumps({'cases':result,'measured_real':False,'release':False},sort_keys=True))
if __name__=='__main__':
    main()
