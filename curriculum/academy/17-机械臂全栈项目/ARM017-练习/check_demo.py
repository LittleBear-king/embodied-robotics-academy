"""Independent hand tables, signed balances and exact break-even checks."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

BLOCKS={
 "extra_unknown":"ADDED_MASS_UNKNOWN","motor_changed":"RELOCATION_COMPARISON_CONFLICT",
 "wrong_origin":"CONTEXT_REJECT","missing_role":"MASS_CONTRACT_REJECT",
 "unsupported_pose":"CONTEXT_REJECT",
}
E={
 "straight":(29600,16500,4500,3500,46100,37600,"proximal"),
 "folded":(10400,7500,4500,3500,17900,18400,"distal"),
 "upward":(0,0,0,0,0,0,"tie"),
 "left_extended":(-29600,-16500,-4500,-3500,-46100,-37600,"proximal"),
 "no_extra_explicit":(29600,16500,4500,0,46100,34100,"proximal"),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r["contract"]!="ARM017-paper-v1" or r["hardware"]!="NOT_RUN" or r["g_paper_m_s2"]!=10:
        raise ValueError("scope")
    cs=r["cases"]
    if set(cs)!=set(E)|set(BLOCKS):
        raise ValueError("inventory")
    for k,state in BLOCKS.items():
        if cs[k]!=dict(state=state):
            raise ValueError(k)
    for k,row in E.items():
        x=cs[k]
        actual=(sum(x["common_g_mm"].values()),x["distal_motor_g_mm"],
                x["proximal_motor_g_mm"],x["added_path_g_mm"],
                x["distal_total_g_mm"],x["proximal_total_g_mm"],x["lower_magnitude"])
        if x["state"]!="PAPER_STATIC_COMPARE" or actual!=row:
            raise ValueError("paper budget "+k)
        d,n=actual[4:6]
        if tuple(F(x[v]) for v in ("distal_Nm","proximal_Nm","proximal_abs_delta_Nm")) != (
            F(d,100000),F(n,100000),F(abs(n)-abs(d),100000)):
            raise ValueError("unit or magnitude")
    expect={}
    for pose,threshold in (("straight",F(1200,7)),("folded",F(300,7))):
        expect[pose]=["proximal" if m<threshold else "distal" for m in range(181)]
    if r["added_mass_grid"]!=expect:
        raise ValueError("break-even mass sweep")
    print("ARM017 PASS: 10 paper cards; 362 independent threshold cells; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
