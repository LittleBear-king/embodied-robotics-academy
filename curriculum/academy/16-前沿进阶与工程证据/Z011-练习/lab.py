"""Exact angle coordinates on fictional printed cards; no device or data access."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

N=4096
ZERO=4080

def principal(d):
    return (d+N//2)%N-N//2

def record(name,c,zero=ZERO,sign=1):
    if not (type(c) is int and 0<=c<N):
        return dict(id=name,code=c,offset=None,sign=sign,status="invalid_code",principal_counts=None,turns=None)
    if zero is None:
        return dict(id=name,code=c,offset=None,sign=sign,status="zero_unverified",principal_counts=None,turns=None)
    if sign not in (-1,1):
        return dict(id=name,code=c,offset=zero,sign=sign,status="direction_unverified",principal_counts=None,turns=None)
    k=principal(sign*(c-zero))
    return dict(id=name,code=c,offset=zero,sign=sign,status="principal_only",principal_counts=k,turns=str(Q(k,N)))

def pair(name,a,b,bound,epoch=True,sign=1):
    d=sign*(b-a)
    st="different_epoch"
    results=None
    if epoch:
        if bound is None:
            st="bound_missing"
        else:
            lo=-((bound+d)//N)
            hi=(bound-d)//N
            results=[d+j*N for j in range(lo,hi+1)]
            st=("inconsistent_bound" if not results else
                "unique_increment" if len(results)==1 else "ambiguous_increment")
    return dict(id=name,codes=[a,b],bound=bound,same_epoch=epoch,sign=sign,status=st,
                increments_counts=results,
                unique_turns=str(Q(results[0],N)) if st=="unique_increment" else None)

def build():
    return dict(schema="Z011-paper-angle-v1",counts_per_turn=N,principal_range="[-1/2,1/2) turn",
       snapshots=[record("zero",4080),record("positive_wrap",16),record("negative_near_zero",4072),
          record("sign_flip",16,sign=-1),record("half_turn",2032),record("offset_ring",16,zero=8),
          record("unverified_zero",16,zero=None),record("unverified_sign",16,sign=None),record("invalid_code",4096)],
       pairs=[
          pair("forward_wrap",4090,6,30),pair("reverse_wrap",6,4090,30),
          pair("joint_sign_flip",4090,6,30,sign=-1),pair("too_small_bound",4090,6,11),
          pair("half_tie",0,2048,2048),pair("wide_but_unique",0,12,2050),
          pair("long_gap",4090,6,4108),pair("missing_bound",4090,6,None),pair("epoch_change",4090,6,30,False),
          pair("same_code_not_zero_proof",4090,4090,4096),
       ],
       references=dict(same_shape_turns=["1/128","129/128","-127/128"],
                       direction_witness_codes=[4080,16],direction_witness_delta=32))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dst=p.parse_args().new_dir; dst.mkdir()
    (dst/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
