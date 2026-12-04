"""Paper mass inventory and static gravity moment. No device interfaces."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

FRAME="paper-upstream-cut-v1"
ROWS={
 "workpiece":dict(m=(115,120,125), x=(58,60,62), kind="carried"),
 "fixture":dict(m=(190,200,210), x=(28,30,32), kind="carried"),
 "cable":dict(m=(36,40,44), x=(45,50,55), kind="moving-segment-only"),
 "wrist":dict(m=(130,140,150), x=(-12,-10,-8), kind="carried"),
}
EXPECTED={k:v["kind"] for k,v in ROWS.items()}

def audit(items,frame=FRAME,scenario="loaded"):
    if frame!=FRAME or scenario not in ("loaded","empty"):
        return dict(state="BOUNDARY_REJECT")
    if set(items)!=set(EXPECTED):
        return dict(state="INVENTORY_REJECT")
    def triple(x):
        return (isinstance(x,(tuple,list)) and len(x)==3 and
                all(type(n) is int for n in x) and x[0]<=x[1]<=x[2])
    mass=[0]*3
    signed=[0]*3
    details={}
    for name in EXPECTED:
        r=items[name]
        if r is None:
            return dict(state="EVIDENCE_UNKNOWN",part=name)
        if r["kind"]!=EXPECTED[name]:
            return dict(state="ROLE_REJECT",part=name)
        m,x=r["m"],r["x"]
        if not triple(m) or not triple(x) or m[0]<0:
            return dict(state="INPUT_REJECT",part=name)
        if name=="workpiece" and ((scenario=="empty" and any(m)) or
                                  (scenario=="loaded" and m[0]<=0)):
            return dict(state="SCENARIO_REJECT",part=name)
        corners=[mm*xx for mm in (m[0],m[2]) for xx in (x[0],x[2])]
        sx=[min(corners),m[1]*x[1],max(corners)]
        details[name]=sx
        mass=[a+b for a,b in zip(mass,m)]
        signed=[a+b for a,b in zip(signed,sx)]
    return dict(state="PAPER_STATIC_VALID",mass_g=mass,signed_g_mm=signed,
                static_moment_N_m=[str(F(k,100000)) for k in signed],
                individual_g_mm=details,center_nominal_mm=str(F(signed[1],mass[1])) if mass[1] else None)

def swap(k,**kw):
    return dict(ROWS,**{k:dict(ROWS[k],**kw)})

def report():
    return dict(contract="ARM009-paper-v1",hardware="NOT_RUN",g_paper_m_s2=10,cases={
      "loaded":audit(ROWS),
      "empty":audit(swap("workpiece",m=(0,0,0)),scenario="empty"),
      "wrong_frame":audit(ROWS,frame="paper-tool-flange"),
      "wrong_cable_extent":audit(swap("cable",kind="whole-assembly")),
      "unknown_workpiece":audit(dict(ROWS,workpiece=None)),
      "missing_wrist":audit({k:r for k,r in ROWS.items() if k!="wrist"}),
      "negative_mass":audit(swap("fixture",m=(-1,200,210))),
      "moving_under_wrong_case":audit(swap("workpiece",m=(0,0,0))),
      "nonmonotone_envelope":audit(swap("wrist",x=(-12,-13,-8))),
      "sign_crossing":audit(swap("cable",x=(-5,0,5))),
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
