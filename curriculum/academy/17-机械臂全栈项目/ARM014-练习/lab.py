"""Fictional torque path role audit, no capacity, device or hardware model."""
import argparse
import json
from pathlib import Path

VERSION="paper-flange-v1"
CANON={
 "shaft":("source","flange","torsion"),
 "face":("flange","tool","torsion"),
 "feature":("flange","tool","torsion"),
 "pilot":("flange","tool","locating"),
 "clamp":("flange","tool","clamping"),
}
BASE_ACTIVE=("shaft","face","pilot","clamp")
PARALLEL=("shaft","face","feature","pilot","clamp")
BASE_VALUES={"shaft":8,"face":8}
BASE_PROOF={k:True for k in CANON}

def s(state,**x):
    return dict(state=state,**x)

def audit(active,values,frame=VERSION,proof=BASE_PROOF,role_overrides=None):
    if frame!=VERSION:
        return s("REFERENCE_REJECT")
    if len(active)!=len(set(active)) or any(k not in CANON for k in active):
        return s("INVENTORY_REJECT")
    roles=role_overrides or {}
    if any(k not in active or CANON[k][2]!=role for k,role in roles.items()):
        return s("ROLE_CONFLICT")
    role_paths={k:[CANON[k][0],CANON[k][1]] for k in active if CANON[k][2]=="torsion"}
    trunk="shaft" in role_paths
    branch=[k for k in role_paths if k!="shaft"]
    if not trunk or not branch:
        return s("NO_DECLARED_TORSION_PATH")
    if any(proof.get(k) is not True for k in role_paths):
        return s("PATH_EVIDENCE_UNKNOWN")
    if values is None or any(k not in values for k in role_paths):
        return s("DISTRIBUTION_UNKNOWN" if len(branch)>1 else "FLOW_EVIDENCE_UNKNOWN")
    if set(values)!=set(role_paths) or any(type(v) is not int or v<0 for v in values.values()):
        return s("FLOW_INPUT_REJECT")
    if values["shaft"]!=8 or sum(values[k] for k in branch)!=8:
        return s("TORQUE_BALANCE_REJECT")
    return s("PAPER_FLOW_CONSERVED",torsion_flow=values,
             excluded_roles={k:CANON[k][2] for k in active if CANON[k][2]!="torsion"},
             endpoint=8,capacity="NOT_CHECKED")

def report():
    return dict(contract="ARM014-paper-v1",hardware="NOT_RUN",cases={
     "face_only":audit(BASE_ACTIVE,BASE_VALUES),
     "feature_only":audit(("shaft","feature","pilot","clamp"),{"shaft":8,"feature":8}),
     "clamp_or_pilot_not_a_path":audit(("shaft","pilot","clamp"),{"shaft":8}),
     "pilot_mislabelled":audit(BASE_ACTIVE,BASE_VALUES,role_overrides={"pilot":"torsion"}),
     "wrong_revision":audit(BASE_ACTIVE,BASE_VALUES,frame="paper-flange-old"),
     "duplicate":audit((*BASE_ACTIVE,"face"),BASE_VALUES),
     "contact_unproven":audit(BASE_ACTIVE,BASE_VALUES,proof=dict(BASE_PROOF,face=None)),
     "guess_from_missing_flow":audit(BASE_ACTIVE,None),
     "parallel_unknown":audit(PARALLEL,{"shaft":8,"face":4}),
     "parallel_known_2_6":audit(PARALLEL,{"shaft":8,"face":2,"feature":6}),
     "parallel_known_6_2":audit(PARALLEL,{"shaft":8,"face":6,"feature":2}),
     "parallel_double_count":audit(PARALLEL,{"shaft":8,"face":8,"feature":8}),
     "unproven_button":audit(BASE_ACTIVE,dict(BASE_VALUES,face=True)),
     "clamp_not_added_as_branch":audit(BASE_ACTIVE,dict(BASE_VALUES,clamp=1)),
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
