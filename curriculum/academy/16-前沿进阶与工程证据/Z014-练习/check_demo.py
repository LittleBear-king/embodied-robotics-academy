"""Hand truth table with reverse power/boundary reconstruction."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

CARDS=(
 ("positive","paper_motoring_balance","6/25 19/100 57/50 21/20"),
 ("saliency","paper_motoring_balance","3/10 1/4 3/2 141/100"),
 ("negative_motoring","paper_motoring_balance","-6/25 -19/100 -57/50 -21/20"),
 ("regeneration","transmission_branch_unqualified","-6/25 -29/100"),
 ("stationary","transmission_branch_unqualified","6/25 19/100"),
 ("dc_bus_current","wrong_current_convention",None),
 ("rms_convention","wrong_current_convention",None),
 ("command_not_current","not_observed_current",None),
 ("not_same_instant","not_same_interval",None),
 ("stale_calibration","calibration_identity_mismatch",None),
 ("outside_paper_domain","outside_linear_coefficients",None),
 ("no_output_model","input_only","6/25 19/100"),
)
def need(p,name):
    if not p: raise ValueError(name)
def build():
    rows=[]
    for i,(name,status,vals) in enumerate(CARDS):
        data=None
        if vals is not None:
            vals=vals.split()
            names=("electromagnetic","shaft","joint_input","load")
            data={k:None for k in names}
            data.update(zip(names,vals))
            if len(vals)==4:
                t,s,j,o=map(Q,vals); direction=-1 if i==2 else 1
                # Power balance with speed 8:1 and three-quarter forward transfer.
                need(j*direction==Q(3,4)*s*8*direction,"power "+name)
                need(o+direction*Q(9,100)==j,"output "+name)
                need(s+direction*Q(1,20)==t,"rotor "+name)
            else:
                need(data["load"] is None,"missing output "+name)
        rows.append(dict(id=name,status=status,values=data,actual_torque_measured=False))
    return dict(schema="Z014-paper-torque-boundary-v1",torque_unit="N m",current_unit="A",
                domain_id="paper-r1",pole_pairs=4,cards=rows)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    wanted=(json.dumps(build(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    need(p.parse_args().report.read_bytes()==wanted,"independent paper torque oracle mismatch")
    print("Z014: twelve hand cards match torque identities and separate boundaries")
if __name__=="__main__":
    main()

