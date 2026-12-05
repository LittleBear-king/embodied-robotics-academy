"""Independent finite paper oracle: enumerate integer increments, not modulo inversion."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

N=4096
POINTS=(
 ("zero",4080,4080,1,0),("positive_wrap",16,4080,1,32),
 ("negative_near_zero",4072,4080,1,-8),("sign_flip",16,4080,-1,-32),
 ("half_turn",2032,4080,1,-2048),("offset_ring",16,8,1,8),
 ("unverified_zero",16,None,1,None),("unverified_sign",16,4080,None,None),
 ("invalid_code",4096,None,1,None),
)
PAIRS=(
 ("forward_wrap",4090,6,30,True,1,[12]),
 ("reverse_wrap",6,4090,30,True,1,[-12]),
 ("joint_sign_flip",4090,6,30,True,-1,[-12]),
 ("too_small_bound",4090,6,11,True,1,[]),
 ("half_tie",0,2048,2048,True,1,[-2048,2048]),
 ("wide_but_unique",0,12,2050,True,1,[12]),
 ("long_gap",4090,6,4108,True,1,[-4084,12,4108]),
 ("missing_bound",4090,6,None,True,1,None),
 ("epoch_change",4090,6,30,False,1,None),
 ("same_code_not_zero_proof",4090,4090,4096,True,1,[-4096,0,4096]),
)

def require(flag,label):
    if not flag:
        raise ValueError(label)

def turns(x):
    return None if x is None else str(Fraction(x,4096))

def oracle():
    snapshots=[]; pairs=[]
    for label,c,z,s,x in POINTS:
        step=None
        if z is not None and s is not None:
            j=next(k for k in range(N) if (z+s*k)%N==c)
            step=j if j<2048 else j-4096
        require(step==x,label)
        status=(dict(unverified_zero="zero_unverified",unverified_sign="direction_unverified",
                     invalid_code="invalid_code").get(label,"principal_only"))
        snapshots.append(dict(id=label,code=c,offset=z,sign=s,status=status,principal_counts=x,turns=turns(x)))
    for label,a,b,B,ok,s,hand in PAIRS:
        if not ok or B is None:
            checked=None
            status="different_epoch" if not ok else "bound_missing"
        else:
            checked=[i for i in range(-B,B+1) if (a+s*i)%4096==b]
            status="inconsistent_bound" if not checked else "unique_increment" if len(checked)==1 else "ambiguous_increment"
        require(checked==hand,label)
        pairs.append(dict(id=label,codes=[a,b],bound=B,same_epoch=ok,sign=s,status=status,
             increments_counts=checked,unique_turns=turns(checked[0]) if checked is not None and len(checked)==1 else None))
    return dict(schema="Z011-paper-angle-v1",counts_per_turn=N,principal_range="[-1/2,1/2) turn",
       snapshots=snapshots,pairs=pairs,
       references=dict(same_shape_turns=["1/128","129/128","-127/128"],direction_witness_codes=[4080,16],
                       direction_witness_delta=32))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    want=(json.dumps(oracle(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    require(p.parse_args().report.read_bytes()==want,"independent paper ring oracle mismatch")
    print("Z011: nineteen paper cards match independent ring walk and bounded enumeration")

if __name__=="__main__":
    main()
