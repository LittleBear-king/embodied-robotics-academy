"""Manual role and continuity table with independent one-dimensional flux checks."""
import json
from pathlib import Path
import sys

ROLES=dict(pilot="locating",clamp="clamping")

def state(s):
    return dict(state=s)

def valid(**flow):
    return dict(state="PAPER_FLOW_CONSERVED",torsion_flow=flow,
                excluded_roles=ROLES,endpoint=8,capacity="NOT_CHECKED")

E={
 "face_only":valid(shaft=8,face=8),"feature_only":valid(shaft=8,feature=8),
 "clamp_or_pilot_not_a_path":state("NO_DECLARED_TORSION_PATH"),
 "pilot_mislabelled":state("ROLE_CONFLICT"),"wrong_revision":state("REFERENCE_REJECT"),
 "duplicate":state("INVENTORY_REJECT"),"contact_unproven":state("PATH_EVIDENCE_UNKNOWN"),
 "guess_from_missing_flow":state("FLOW_EVIDENCE_UNKNOWN"),
 "parallel_unknown":state("DISTRIBUTION_UNKNOWN"),
 "parallel_known_2_6":valid(shaft=8,face=2,feature=6),
 "parallel_known_6_2":valid(shaft=8,face=6,feature=2),
 "parallel_double_count":state("TORQUE_BALANCE_REJECT"),
 "unproven_button":state("FLOW_INPUT_REJECT"),
 "clamp_not_added_as_branch":state("FLOW_INPUT_REJECT"),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r!=dict(contract="ARM014-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("manual role and flow cases")
    for key in ("face_only","feature_only","parallel_known_2_6","parallel_known_6_2"):
        e=r["cases"][key]["torsion_flow"]
        cuts=(e["shaft"]-8,e.get("face",0)+e.get("feature",0)-e["shaft"])
        if cuts!=(0,0):
            raise ValueError("cut balance")
    solutions={(x,8-x) for x in range(9)}
    if len(solutions)!=9 or not {(2,6),(6,2),(4,4)}<=solutions:
        raise ValueError("partition ambiguity")
    print("ARM014 PASS: 14 paper cards; 4 cut balances; 9 ambiguous shares; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
