"""Fictional printed bracket review; no stress, strength, testing or printer interface."""
import argparse
import json
from pathlib import Path

BASE=dict(role="paper-ear", build="lot-paper-2", recorded_build="lot-paper-2",
          frame="paper-lug-v1", normal=(0,0,1), force=(3,0,4),
          crack="along-layer", evidence=True)
AXES={(1,0,0),(0,1,0),(0,0,1)}

def s(state,**kw):return dict(state=state,**kw)

def audit(v):
    if v["frame"]!="paper-lug-v1" or v["role"]!="paper-ear" or v["recorded_build"]!=v["build"]:
        return s("CONTEXT_REJECT")
    if v["normal"] is None or v["force"] is None or v["evidence"] is not True:
        return s("EVIDENCE_UNKNOWN")
    n,p=v["normal"],v["force"]
    if tuple(n) not in AXES or len(p)!=3 or any(type(x) is not int for x in (*n,*p)):
        return s("VECTOR_CONTRACT_REJECT")
    total=sum(d*d for d in p)
    if not total:
        return s("NO_LOAD_PROJECTION")
    h=sum(a*b for a,b in zip(n,p))
    shear=total-h*h
    if v["crack"] not in ("along-layer","across-layer","unknown"):
        return s("OBSERVATION_REJECT")
    if v["crack"]=="unknown":
        diagnostic="CRACK_RELATION_UNKNOWN"
    elif v["crack"]=="along-layer" and h>0:
        diagnostic="COMPATIBLE_NOT_CAUSAL"
    else:
        diagnostic="SUPPORTS_OTHER_HYPOTHESES"
    return s("PAPER_PROJECTION",normal_component=h,tangent_squared=shear,total_squared=total,
             diagnostic=diagnostic,strength="NOT_CHECKED")

def report():
    def card(**other):return audit(dict(BASE,**other))
    return dict(contract="ARM015-paper-v1",hardware="NOT_RUN",cases={
      "mixed_opening":card(),
      "flipped_build_axes":card(normal=(1,0,0)),
      "in_plane_only":card(force=(5,0,0)),
      "normal_opening":card(force=(0,0,5)),
      "normal_closing":card(force=(0,0,-5)),
      "visible_across":card(crack="across-layer"),
      "crack_direction_missing":card(crack="unknown"),
      "whole_part_wrong_frame":card(frame="paper-table-v1"),
      "wrong_print_lot":card(recorded_build="lot-paper-1"),
      "support_image_missing":card(evidence=None),
      "missing_normal":card(normal=None),
      "unapproved_diagonal":card(normal=(1,0,1)),
      "zero_force":card(force=(0,0,0)),
      "crack_label_invalid":card(crack="guessed")
    })

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    (out/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
