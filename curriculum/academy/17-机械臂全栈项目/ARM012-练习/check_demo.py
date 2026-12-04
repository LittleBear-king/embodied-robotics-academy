"""Independent paper cards, reference geometry and bounded wrap enumeration."""
import json
from pathlib import Path
import sys

def s(x,**kw):return dict(state=x,**kw)
G=s("PAPER_MECHANICAL_ZERO",dot=16,cross=0)
N=s("BLOCKED_BY_GEOMETRY")

def card(g,e):return dict(geometry=g,encoder=e)

E={
 "normal_wrap":card(G,s("PAPER_MAPPED",raw_zero=4090,raw_query=6,residue=12,mechanical_signed_counts=12)),
 "reverse_encoder_direction":card(G,s("PAPER_MAPPED",raw_zero=4090,raw_query=6,residue=12,mechanical_signed_counts=-12)),
 "geometry_without_encoder":card(G,s("ENCODER_UNPROVEN")),
 "tempting_raw_zero_wrong_geometry":card(s("OPPOSITE_RAY",dot=-16,cross=0),N),
 "quarter_turn":card(s("DIRECTION_REJECT",dot=0,cross=16),N),
 "outside_plane_same_projection":card(s("OUTSIDE_WITNESS_PLANE"),N),
 "wrong_length":card(s("WITNESS_LENGTH_REJECT"),N),
 "mirrored_key":card(s("REFERENCE_REJECT"),N),
 "opposite_axis":card(s("REFERENCE_REJECT"),N),
 "missing_key":card(s("DATUM_OBSERVATION_UNKNOWN"),N),
 "old_geometry":card(s("DATUM_IDENTITY_REJECT"),N),
 "old_encoder":card(G,s("ENCODER_IDENTITY_REJECT")),
 "sign_missing":card(G,s("ENCODER_SIGN_UNPROVEN")),
 "no_path_bound":card(G,s("BRANCH_UNPROVEN")),
 "exact_half_turn":card(G,s("HALF_TURN_AMBIGUITY")),
 "bad_raw":card(G,s("RAW_CONTRACT_REJECT")),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r!=dict(contract="ARM012-paper-v1",hardware="NOT_RUN",cases=E):
        raise ValueError("independent card table")
    seen=[i for i in range(-2048,2049) if (4090+i)%4096==6]
    tie=[i for i in range(-2048,2049) if (4090+i)%4096==2042]
    if seen!=[12] or tie!=[-2048,2048]:
        raise ValueError("bounded residues")
    print("ARM012 PASS: 16 synthetic cards; 4097 bounded integers for both residues; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
