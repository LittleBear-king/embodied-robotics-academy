"""Paper affine calibration and independent check cards; no live inputs."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
import json

# Each row is (reference x, time t, indicated y).
TRAIN=((0,0,1),(2,0,5),(0,2,2),(2,2,6))
ALIASED=((0,0,1),(1,1,Q(7,2)),(2,2,6))
MODELS={"constant":(2,1,0),"time_aware":(2,1,Q(1,2))}
CARD=(
 ("midpoint",1,1,Q(7,2),"baseline-A",True,True),
 ("right_anchor",2,2,6,"baseline-A",True,True),
 ("left_zero",0,0,1,"baseline-A",True,True),
 ("independent_shift",1,1,Q(9,2),"baseline-A",True,True),
 ("flag_boundary",1,1,4,"baseline-A",True,True),
 ("extrapolation",1,3,Q(9,2),"baseline-A",True,True),
 ("new_epoch",1,1,Q(7,2),"baseline-B",True,True),
 ("no_reference",None,1,Q(7,2),"baseline-A",False,True),
 ("unverified_time",1,1,Q(7,2),"baseline-A",True,False),
)
def rank(rows):
    R=[list(map(Q,r)) for r in rows]
    i=0
    for j in range(len(R[0])):
        k=next((k for k in range(i,len(R)) if R[k][j]),None)
        if k is None: continue
        R[k],R[i]=R[i],R[k]
        for k in range(i+1,len(R)):
            z=R[k][j]/R[i][j]
            R[k]=[a-z*b for a,b in zip(R[k],R[i])]
        i+=1
    return i
def design(rows):
    X=[(x,1,t) for x,t,_ in rows]
    a=rank(X)
    b=rank([r+(y,) for r,(_,_,y) in zip(X,rows)])
    return dict(rank=a,augmented=b,columns=3,unique=a==b==3)
def card(row):
    name,x,t,y,epoch,ref,clock=row
    if not ref: status="reference_missing"
    elif not clock: status="time_unverified"
    elif epoch!="baseline-A": status="epoch_mismatch"
    elif not 0<=t<=2: status="outside_calibration_span"
    elif x is None or not 0<=x<=2: status="outside_reference_range"
    else: status="checked"
    out=None
    if status=="checked":
        out={}
        for k,(g,b,d) in MODELS.items():
            estimate=(Q(y)-b-d*t)/g
            r=estimate-x
            out[k]=dict(corrected=str(estimate),residual=str(r),flag=abs(r)>Q(1,4))
    return dict(id=name,status=status,models=out)
def build():
    return dict(schema="Z015-paper-calibration-v1",unit="synthetic_reading_unit",
       designs=dict(crossed=design(TRAIN),confounded=design(ALIASED),
          indistinguishable_coefficients=[["2","1","1/2"],["5/2","1","0"]]),
       threshold="1/4",card_results=[card(row) for row in CARD])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    out=p.parse_args().new_dir; out.mkdir()
    (out/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")
if __name__=="__main__":
    main()

