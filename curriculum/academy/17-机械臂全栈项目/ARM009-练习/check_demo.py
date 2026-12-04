"""Independent hand table and bounded Cartesian product of extrema."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys

E={
 "missing_wrist":dict(state="INVENTORY_REJECT"),
 "moving_under_wrong_case":dict(state="SCENARIO_REJECT",part="workpiece"),
 "negative_mass":dict(state="INPUT_REJECT",part="fixture"),
 "nonmonotone_envelope":dict(state="INPUT_REJECT",part="wrist"),
 "unknown_workpiece":dict(state="EVIDENCE_UNKNOWN",part="workpiece"),
 "wrong_cable_extent":dict(state="ROLE_REJECT",part="cable"),
 "wrong_frame":dict(state="BOUNDARY_REJECT"),
}
EXPECT={
 "loaded":([471,500,529],[11810,13800,15850],"138/5"),
 "empty":([356,380,404],[5140,6600,8100],"330/19"),
 "sign_crossing":([471,500,529],[9970,11800,13650],"118/5"),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r["contract"]!="ARM009-paper-v1" or r["hardware"]!="NOT_RUN" or r["g_paper_m_s2"]!=10:
        raise ValueError("scope")
    cs=r["cases"]
    if set(cs)!=set(E)|set(EXPECT):
        raise ValueError("inventory")
    for name,v in E.items():
        if cs[name]!=v:
            raise ValueError(name)
    visits=0
    for k,(m,s,c) in EXPECT.items():
        v=cs[k]
        if v["state"]!="PAPER_STATIC_VALID" or v["mass_g"]!=m or v["signed_g_mm"]!=s or v["center_nominal_mm"]!=c:
            raise ValueError("manual: "+k)
        if list(map(F,v["static_moment_N_m"]))!=[F(10*z,1000000) for z in s]:
            raise ValueError("conversion")
        weights=((0,0) if k=="empty" else (115,125),(190,210),(36,44),(130,150))
        arms=((58,62),(28,32),(-5,5) if k=="sign_crossing" else (45,55),(-12,-8))
        extrema=[]
        for ws in product(*weights):
            for xs in product(*arms):
                extrema.append(sum(w*x for w,x in zip(ws,xs)))
        visits+=len(extrema)
        if (min(extrema),max(extrema))!=(s[0],s[-1]):
            raise ValueError("corner extrema")
    if cs["sign_crossing"]["individual_g_mm"]["cable"]!=[-220,0,220]:
        raise ValueError("crossing arm zero")
    print(f"ARM009 PASS: 10 synthetic cards; {visits} nested corners; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
