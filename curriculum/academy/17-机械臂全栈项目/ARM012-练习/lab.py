"""Paper mechanical datum is independent from integer encoder records."""
import argparse
import json
from pathlib import Path

identity=("paper-shoulder","jig-r3",2)
S=dict(identity=identity, center=(0,0,0),fixed=(4,0,0),key=(1,2,0),
       axis=(0,0,1),moving=(4,0,0))
ENC=dict(identity=identity, zero_raw=4090, query_raw=6,
         direction=1, direction_witness=True, half_turn_bound=True)
MOD=4096

def result(state,**kwargs):
    return dict(state=state,**kwargs)

def geometry(row):
    if row["identity"]!=identity:
        return result("DATUM_IDENTITY_REJECT")
    if any(row[k] is None for k in ("center","fixed","key","axis","moving")):
        return result("DATUM_OBSERVATION_UNKNOWN")
    if (row["center"],row["fixed"],row["key"],row["axis"])!=(
        (0,0,0),(4,0,0),(1,2,0),(0,0,1)):
        return result("REFERENCE_REJECT")
    dx,dy,dz=row["moving"]
    if dz!=0:
        return result("OUTSIDE_WITNESS_PLANE")
    if dx*dx+dy*dy!=16:
        return result("WITNESS_LENGTH_REJECT")
    dot=4*dx
    cross=4*dy
    if cross!=0:
        return result("DIRECTION_REJECT",dot=dot,cross=cross)
    if dot<=0:
        return result("OPPOSITE_RAY",dot=dot,cross=cross)
    return result("PAPER_MECHANICAL_ZERO",dot=dot,cross=cross)

def mapping(geo,e):
    if geo["state"]!="PAPER_MECHANICAL_ZERO":
        return result("BLOCKED_BY_GEOMETRY")
    if e is None:
        return result("ENCODER_UNPROVEN")
    if e["identity"]!=identity:
        return result("ENCODER_IDENTITY_REJECT")
    if e["direction_witness"] is not True or type(e["direction"]) is not int or abs(e["direction"])!=1:
        return result("ENCODER_SIGN_UNPROVEN")
    if e["half_turn_bound"] is not True:
        return result("BRANCH_UNPROVEN")
    a,b=e["zero_raw"],e["query_raw"]
    if any(type(v) is not int or not 0<=v<MOD for v in (a,b)):
        return result("RAW_CONTRACT_REJECT")
    residue=(b-a)%MOD
    if residue==MOD//2:
        return result("HALF_TURN_AMBIGUITY")
    d=residue if residue<MOD//2 else residue-MOD
    return result("PAPER_MAPPED",raw_zero=a,raw_query=b,residue=residue,
                  mechanical_signed_counts=d*e["direction"])

def audit(row,e):
    g=geometry(row)
    return dict(geometry=g,encoder=mapping(g,e))

def report():
    return dict(contract="ARM012-paper-v1",hardware="NOT_RUN",cases={
      "normal_wrap":audit(S,ENC),
      "reverse_encoder_direction":audit(S,dict(ENC,direction=-1)),
      "geometry_without_encoder":audit(S,None),
      "tempting_raw_zero_wrong_geometry":audit(dict(S,moving=(-4,0,0)),dict(ENC,zero_raw=0)),
      "quarter_turn":audit(dict(S,moving=(0,4,0)),ENC),
      "outside_plane_same_projection":audit(dict(S,moving=(4,0,1)),ENC),
      "wrong_length":audit(dict(S,moving=(3,0,0)),ENC),
      "mirrored_key":audit(dict(S,key=(1,-2,0)),ENC),
      "opposite_axis":audit(dict(S,axis=(0,0,-1)),ENC),
      "missing_key":audit(dict(S,key=None),ENC),
      "old_geometry":audit(dict(S,identity=("paper-shoulder","jig-r3",1)),ENC),
      "old_encoder":audit(S,dict(ENC,identity=("paper-shoulder","jig-r3",1))),
      "sign_missing":audit(S,dict(ENC,direction_witness=False)),
      "no_path_bound":audit(S,dict(ENC,half_turn_bound=False)),
      "exact_half_turn":audit(S,dict(ENC,query_raw=2042)),
      "bad_raw":audit(S,dict(ENC,query_raw=4096)),
    })

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--new-dir",type=Path,required=True)
    d=parser.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
