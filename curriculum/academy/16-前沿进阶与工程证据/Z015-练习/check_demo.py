"""Independent hand calibration oracle: endpoint contrasts and exact residuals."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

TABLE=(
 ("midpoint","checked","5/4","1/4","1","0"),
 ("right_anchor","checked","5/2","1/2","2","0"),
 ("left_zero","checked","0","0","0","0"),
 ("independent_shift","checked","7/4","3/4","3/2","1/2"),
 ("flag_boundary","checked","3/2","1/2","5/4","1/4"),
 ("extrapolation","outside_calibration_span",None,None,None,None),
 ("new_epoch","epoch_mismatch",None,None,None,None),
 ("no_reference","reference_missing",None,None,None,None),
 ("unverified_time","time_unverified",None,None,None,None),
)
def need(flag,label):
    if not flag: raise ValueError(label)
def result():
    bias=Q(1)
    gain=Q(5-1,2)
    drift=Q(2-1,2)
    need((gain,bias,drift)==(2,1,Q(1,2)),"crossed slopes")
    # A second expression has the same meaning on the tied design x=t.
    for t in (0,1,2):
        need((gain+drift)*t+bias==Q(5,2)*t+1,"alias witness")
    card_results=[]
    for i,(name,status,c0,r0,c1,r1) in enumerate(TABLE):
        models=None
        if status=="checked":
            x,t,y=((1,1,Q(7,2)),(2,2,6),(0,0,1),(1,1,Q(9,2)),(1,1,4))[i]
            need((Q(c0)-x,Q(c1)-x)==(Q(r0),Q(r1)),name)
            # Reconstruct original indicated value from each hand correction.
            need(gain*Q(c0)+bias==y and gain*Q(c1)+bias+drift*t==y,name)
            models={k:dict(corrected=c,residual=r,flag=abs(Q(r))*4>1)
                    for k,c,r in (("constant",c0,r0),("time_aware",c1,r1))}
        card_results.append(dict(id=name,status=status,models=models))
    return dict(schema="Z015-paper-calibration-v1",unit="synthetic_reading_unit",threshold="1/4",
       designs=dict(crossed=dict(rank=3,augmented=3,columns=3,unique=True),
           confounded=dict(rank=2,augmented=2,columns=3,unique=False),
           indistinguishable_coefficients=[["2","1","1/2"],["5/2","1","0"]]),
       card_results=card_results)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    wanted=(json.dumps(result(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    need(p.parse_args().report.read_bytes()==wanted,"paper calibration oracle mismatch")
    print("Z015: hand calibration, exact residuals, and identity gates agree")
if __name__=="__main__":
    main()

