"""Exact classroom current/torque snapshots; no hardware or external records."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

BASE=dict(iq=Q(2),id_=Q(0),unit="q_amplitude_A",stage="sample",paired=True,version="paper-r1",
          omega=Q(8),motor_loss=Q(1,50),rotor_rate=Q(3,100),output_loss=Q(1,25),
          output_rate=Q(1,20),ratio=Q(8),eff=Q(3,4),scope="forward_replay")
CASES=(
 ("positive",{}),("saliency",{"id_":Q(-1)}),
 ("negative_motoring",{"iq":Q(-2),"omega":Q(-8),"motor_loss":Q(-1,50),"rotor_rate":Q(-3,100),
                      "output_loss":Q(-1,25),"output_rate":Q(-1,20)}),
 ("regeneration",{"iq":Q(-2)}),("stationary",{"omega":Q(0)}),
 ("dc_bus_current",{"unit":"dc_bus_A"}),("rms_convention",{"unit":"phase_rms_A"}),
 ("command_not_current",{"stage":"command"}),("not_same_instant",{"paired":False}),
 ("stale_calibration",{"version":"paper-r2"}),("outside_paper_domain",{"iq":Q(4)}),
 ("no_output_model",{"scope":"electromagnetic_only"}),
)

def decide(row):
    r=row
    if r["unit"]!="q_amplitude_A": return "wrong_current_convention",None
    if r["stage"]!="sample": return "not_observed_current",None
    if not r["paired"]: return "not_same_interval",None
    if r["version"]!="paper-r1": return "calibration_identity_mismatch",None
    Id,Iq=r["id_"],r["iq"]
    if abs(Id)>2 or abs(Iq)>3: return "outside_linear_coefficients",None
    tau=6*(Q(1,50)-Id/200)*Iq
    shaft=tau-r["motor_loss"]-r["rotor_rate"]
    ans=dict(electromagnetic=str(tau),shaft=str(shaft),joint_input=None,load=None)
    if r["scope"]!="forward_replay": return "input_only",ans
    if shaft*r["omega"]<=0: return "transmission_branch_unqualified",ans
    joint=r["ratio"]*r["eff"]*shaft
    load=joint-r["output_loss"]-r["output_rate"]
    ans.update(joint_input=str(joint),load=str(load))
    return "paper_motoring_balance",ans

def build():
    cards=[]
    for name,patch in CASES:
        status,values=decide(BASE|patch)
        cards.append(dict(id=name,status=status,values=values,actual_torque_measured=False))
    return dict(schema="Z014-paper-torque-boundary-v1",torque_unit="N m",current_unit="A",
                domain_id="paper-r1",pole_pairs=4,cards=cards)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    d=p.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()

