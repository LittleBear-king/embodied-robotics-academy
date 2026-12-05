"""Z028 paper-only series compliance and boundary checks."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def equivalent(k1,k2):
    if min(k1,k2)<=0:
        raise ValueError("invalid spring")
    return 1/(1/F(k1)+1/F(k2))


def evaluate(k1,k2,x,y,zero,qualified="eligible"):
    no=dict(equivalent=None,delta=None,torque=None,first=None,second=None,energy=None,midpoint=None)
    if qualified!="eligible":
        return dict(reason=qualified,**no)
    k=equivalent(k1,k2)
    d=F(x)-F(y)-F(zero)
    t=k*d
    a=t/F(k1)
    b=t/F(k2)
    # This ledger assumes the known total zero lies at the left interface.
    return dict(reason="eligible",equivalent=str(k),delta=str(d),torque=str(t),first=str(a),second=str(b),
                energy=str(k*d*d/2),midpoint=str(F(y)+b))


def follower(k,j,w):
    denom=k-j*w*w
    return None if denom==0 else str(F(k,denom))


def run():
    rows=dict(primary=evaluate(6,3,4,1,1),swapped=evaluate(3,6,4,1,1),
              sign=evaluate(6,3,0,1,1),zero=evaluate(6,3,2,1,1),
              mismatch=evaluate(6,3,4,1,1,"time_binding_missing"),
              intermediate_inertia=evaluate(6,3,4,1,1,"internal_torque_not_shared"),
              missing_zero=evaluate(6,3,4,1,None,"unloaded_zero_unknown"),
              out_of_domain=evaluate(6,3,4,1,1,"linear_domain_unqualified"),
              no_output=evaluate(6,3,4,None,1,"output_angle_missing"))
    return dict(rows=rows,assumption_change=dict(parallel_stiffness="9",parallel_torque="18",
                                                branch1_local_torque="4",branch2_local_torque="3",midpoint_net="1"),
                follower_ratio={"static":follower(4,1,0),"w1":follower(4,1,1),"w2":follower(4,1,2),"w3":follower(4,1,3)})


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
