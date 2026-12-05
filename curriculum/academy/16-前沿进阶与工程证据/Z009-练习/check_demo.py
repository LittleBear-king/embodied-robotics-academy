"""Independent paper oracle: positive contrasts, partner negation, 2x2 minors."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
from itertools import combinations

MODELS=("baseline","gravity_alias","damping_candidate")
CASES=(
 ("fit","fit_positive","fit_negative",(-21,-15,-21,-21),(3,3)),
 ("hold","hold_positive","hold_negative",(-9,-15,-21,-9),(3,-3)),
 ("hold","hold_release_positive","hold_release_negative",(-15,-15,-21,-15),(3,0)),
 ("challenge","new_positive","new_negative",(-33,-20,-28,-32),(4,6)),
)
HAND={
 "fit": (("6/5","36/25","6/5"),("0","0","0"),("0","0","0")),
 "hold": (("3/5","18/25","6/5"),("9/5","18/5","12/5"),("0","0","0")),
 "challenge": (("13/5","169/25","13/5"),("1","1","1"),("1/5","1/25","1/5")),
}

def require(flag,label):
    if not flag:
        raise ValueError(label)

def expected():
    r=[]
    for part,pos,neg,(t,*models),_ in CASES:
        for ident,sgn in ((pos,1),(neg,-1)):
            r.append(dict(id=ident,partition=part,gate="eligible",observed=str(Q(sgn*t,5)),
                predicted={n:str(Q(sgn*m,5)) for n,m in zip(MODELS,models)},
                residual={n:str(Q(sgn*(t-m),5)) for n,m in zip(MODELS,models)}))
    for key,g in (("unknown_scale","unit_unverified"),("different_instant","time_unpaired")):
        r.append(dict(id=key,partition="hold",gate=g,observed=None,predicted=None,residual=None))
    parts={}
    for block,hand in HAND.items():
        # For antisymmetric pairs the signed mean vanishes; magnitudes averaged only once.
        design=[a for b,_,_,_,a in CASES if b==block]
        mat=[(j*s,j*w) for s,w in design for j in (1,-1)]
        det=Q(sum((s*u-t*w)**2 for (s,w),(t,u) in combinations(mat,2)),625)
        sums=[Q(sum(a*b for a,b in pairs),25) for pairs in
              ([(s,s) for s,_ in mat],[(s,w) for s,w in mat],[(w,w) for _,w in mat])]
        metrics={}
        for n,bench in zip(MODELS,hand):
            a=[abs(Q(x['residual'][n])) for x in r if x['partition']==block and x['gate']=='eligible']
            mean=sum(a)/len(a)
            second=sum(v*v for v in a)/len(a)
            require(tuple(map(str,(mean,second,max(a))))==bench,block+n)
            metrics[n]=dict(mean="0",mae=bench[0],mse=bench[1],max_abs=bench[2])
        parts[block]=dict(count=len(mat),coverage=dict(gram=list(map(str,sums)),
            determinant=str(det),rank=2 if det else 1),metrics=metrics)
    return dict(schema="Z009-synthetic-residuals-v1",residual_convention="observed_minus_prediction",
                same_snapshot_required=True,rows=r,partitions=parts)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    wanted=(json.dumps(expected(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    require(p.parse_args().report.read_bytes()==wanted,"independent residual oracle mismatch")
    print("Z009: contrast identities, hand metrics, Gram minors and excluded rows match")

if __name__=="__main__":
    main()
