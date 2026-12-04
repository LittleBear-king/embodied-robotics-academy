"""Synthetic side projection about a paper shoulder; no dynamics or motor sizing."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

FRAME="paper-shoulder-v2"
COMMON={"upper":100,"forearm":80,"cargo":120}
POSES={"straight":(1,1),"folded":(1,-1),"upward":(0,0),"left_extended":(-1,-1)}
STOCK=dict(frame=FRAME,common=COMMON,distal_motor=150,proximal_motor=150,extra=50)

def s(x,**kw):
    return dict(state=x,**kw)

def evaluate(placement,case):
    if case["frame"]!=FRAME or placement not in POSES:
        return s("CONTEXT_REJECT")
    if case["extra"] is None:
        return s("ADDED_MASS_UNKNOWN")
    if (set(case["common"])!=set(COMMON) or
        any(type(n) is not int or n<0 for n in (*case["common"].values(),
                       case["distal_motor"],case["proximal_motor"],case["extra"]))):
        return s("MASS_CONTRACT_REJECT")
    if case["distal_motor"]!=case["proximal_motor"]:
        return s("RELOCATION_COMPARISON_CONFLICT")
    u,v=POSES[placement]
    x=dict(upper=40*u,forearm=80*u+30*v,cargo=80*u+60*v)
    common={k:case["common"][k]*x[k] for k in x}
    base=sum(common.values())
    moved=case["distal_motor"]*x["forearm"]
    near=case["proximal_motor"]*30*u
    added=case["extra"]*70*u
    d,n=base+moved,base+near+added
    abs_delta=abs(n)-abs(d)
    return s("PAPER_STATIC_COMPARE",common_g_mm=common,distal_motor_g_mm=moved,
             proximal_motor_g_mm=near,added_path_g_mm=added,
             distal_total_g_mm=d,proximal_total_g_mm=n,
             distal_Nm=str(F(d,100000)),proximal_Nm=str(F(n,100000)),
             proximal_abs_delta_Nm=str(F(abs_delta,100000)),
             lower_magnitude="proximal" if abs_delta<0 else "distal" if abs_delta>0 else "tie")

def report():
    grid={pose:[evaluate(pose,dict(STOCK,extra=m))["lower_magnitude"] for m in range(181)]
          for pose in ("straight","folded")}
    return dict(contract="ARM017-paper-v1",hardware="NOT_RUN",g_paper_m_s2=10,added_mass_grid=grid,cases={
      "straight":evaluate("straight",STOCK),
      "folded":evaluate("folded",STOCK),
      "upward":evaluate("upward",STOCK),
      "left_extended":evaluate("left_extended",STOCK),
      "no_extra_explicit":evaluate("straight",dict(STOCK,extra=0)),
      "extra_unknown":evaluate("straight",dict(STOCK,extra=None)),
      "motor_changed":evaluate("straight",dict(STOCK,proximal_motor=120)),
      "wrong_origin":evaluate("straight",dict(STOCK,frame="paper-flange")),
      "missing_role":evaluate("straight",dict(STOCK,common={"upper":100,"forearm":80})),
      "unsupported_pose":evaluate("runtime-feedback",STOCK),
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
