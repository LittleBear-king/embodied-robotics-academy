"""Ideal civil arm architectures; point geometry only, no command or planner."""
import argparse
from itertools import product
import json
from pathlib import Path

FRAME="paper-table-v3"
L1,L2=5,3
MODELS=("planar","scara","yaw_elbow")

def status(state,**extra):
    return dict(state=state,**extra)

def annulus(q):
    if q<(L1-L2)**2:
        return status("RADIAL_INNER")
    if q>(L1+L2)**2:
        return status("RADIAL_OUTER")
    return status("POINT_WITNESS",boundary=q in ((L1-L2)**2,(L1+L2)**2))

def evaluate(p,frame=FRAME,mode="position_only"):
    if frame!=FRAME:
        return status("FRAME_REJECT")
    if mode!="position_only":
        return status("POSE_UNCHECKED")
    if len(p)!=3 or any(type(x) is not int for x in p):
        return status("INPUT_REJECT")
    x,y,z=p
    rho=x*x+y*y
    plane=annulus(rho) if z==0 else status("PLANE_MISMATCH")
    sc=annulus(rho) if -1<=z<=3 else status("STROKE_MISMATCH")
    if sc["state"]=="POINT_WITNESS":
        sc["stroke_edge"]=z in (-1,3)
    elbow=annulus(rho+z*z)
    if elbow["state"]=="POINT_WITNESS":
        elbow["yaw_undetermined_by_position"]=rho==0
    return dict(planar=plane,scara=sc,yaw_elbow=elbow)

def report():
    cards={
      "shared_mid":evaluate((4,0,0)),
      "above_plane":evaluate((4,0,2)),
      "above_stroke_only_elbow":evaluate((5,0,4)),
      "near_above_only_elbow":evaluate((1,0,2)),
      "center_hole":evaluate((1,0,0)),
      "scara_not_elbow":evaluate((8,0,2)),
      "overhead_yaw_undetermined":evaluate((0,0,3)),
      "outer_edges":evaluate((8,0,0)),
      "scara_stroke_edge":evaluate((4,0,3)),
      "below_common_bounds":evaluate((4,0,-2)),
      "wrong_frame":evaluate((4,0,0),"paper-tool"),
      "pose_not_in_scope":evaluate((4,0,0),mode="require_tool_tilt"),
      "boolean_coordinate":evaluate((4,False,0)),
    }
    grid=[]
    for p in product(range(-2,3),range(-2,3),range(-2,5)):
        z=evaluate(p)
        grid.append([list(p),[k for k in MODELS if z[k]["state"]=="POINT_WITNESS"]])
    return dict(contract="ARM011-paper-v1",hardware="NOT_RUN",collision="NOT_CHECKED",cards=cards,grid=grid)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
