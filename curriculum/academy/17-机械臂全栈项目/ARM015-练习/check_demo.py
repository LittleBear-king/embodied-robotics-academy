"""Hand expectation and independent coordinate-deletion projection check."""
import json
from pathlib import Path
import sys

def s(x):return dict(state=x)

def row(n,t,diag):
    return dict(state="PAPER_PROJECTION",normal_component=n,tangent_squared=t,total_squared=25,
                diagnostic=diag,strength="NOT_CHECKED")

C="COMPATIBLE_NOT_CAUSAL"
N="SUPPORTS_OTHER_HYPOTHESES"
U="CRACK_RELATION_UNKNOWN"
E={
 "mixed_opening":row(4,9,C),"flipped_build_axes":row(3,16,C),
 "in_plane_only":row(0,25,N),"normal_opening":row(5,0,C),
 "normal_closing":row(-5,0,N),"visible_across":row(4,9,N),
 "crack_direction_missing":row(4,9,U),
 "whole_part_wrong_frame":s("CONTEXT_REJECT"),"wrong_print_lot":s("CONTEXT_REJECT"),
 "support_image_missing":s("EVIDENCE_UNKNOWN"),"missing_normal":s("EVIDENCE_UNKNOWN"),
 "unapproved_diagonal":s("VECTOR_CONTRACT_REJECT"),"zero_force":s("NO_LOAD_PROJECTION"),
 "crack_label_invalid":s("OBSERVATION_REJECT"),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r!=dict(contract="ARM015-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("manual card table")
    independent=((3,0,4),(3,0,4),(5,0,0),(0,0,5),(0,0,-5),(3,0,4),(3,0,4))
    for key,vector in zip(list(E)[:7],independent):
        normal_axis=0 if key=="flipped_build_axes" else 2
        case=r["cases"][key]
        tangent=[a for i,a in enumerate(vector) if i!=normal_axis]
        if case["tangent_squared"]!=sum(a**2 for a in tangent) or vector[normal_axis]!=case["normal_component"]:
            raise ValueError("independent coordinate removal")
    print("ARM015 PASS: 14 paper cards; 7 independent coordinate removals; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
