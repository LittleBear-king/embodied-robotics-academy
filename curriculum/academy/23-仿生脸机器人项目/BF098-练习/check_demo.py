"""Independent expected decisions and SVG structure/digest checks."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

OK="PAPER_ALLOWED"
BLOCK="PAPER_BLOCKED"

def sources(state,**s):
    return dict(state=state,sources={k.replace("_","-"):v for k,v in s.items()})

EXP={
  "selfmade":sources(OK,paper_cues=OK,paper_geometry=OK),
  "selfmade_expired":sources(BLOCK,paper_cues="OUTSIDE_TERM",paper_geometry="OUTSIDE_TERM"),
  "selfmade_wrong_audience":sources(BLOCK,paper_cues="SCOPE_DENIED",paper_geometry="SCOPE_DENIED"),
  "selfmade_missing_geometry_grant":sources(BLOCK,paper_cues=OK,paper_geometry="UNPROVEN_GRANT"),
  "selfmade_conflicting_geometry":sources(BLOCK,paper_cues=OK,paper_geometry="AMBIGUOUS_GRANT"),
  "fiction_eve":sources(OK,fiction_shot=OK),
  "fiction_withdrawal_boundary":sources(BLOCK,fiction_shot="WITHDRAWN"),
  "fiction_expiry_boundary":sources(BLOCK,fiction_shot="OUTSIDE_TERM"),
  "fiction_wrong_use":sources(BLOCK,fiction_shot="SCOPE_DENIED"),
  "fiction_wrong_channel":sources(BLOCK,fiction_shot="SCOPE_DENIED"),
  "fiction_unknown_time":dict(state="UNKNOWN_TIME"),
  "mixed_denied_withdrawn":sources(BLOCK,fiction_shot="WITHDRAWN",fiction_score=OK),
  "missing_parent":dict(state="UNKNOWN_ORIGIN"),
  "cycle":dict(state="CYCLE"),
}

def verify(path):
    r=json.loads((path/"report.json").read_text(encoding="utf-8"))
    d=(path/"abstract-cues.svg").read_bytes()
    if r["version"]!="BF098-paper-v1" or r["cases"]!=EXP:
        raise ValueError("policy outcome")
    if sha256(d).hexdigest()!=r["abstract_sha256"]:
        raise ValueError("digest")
    if r["cues"]!=[[0,0],[2,4],[4,1],[6,0]]:
        raise ValueError("cue identity")
    root=ET.fromstring(d)
    ns="{http://www.w3.org/2000/svg}"
    if root.tag!=ns+"svg" or tuple(x.tag for x in root)!=(ns+"title",ns+"rect",ns+"path",ns+"polyline"):
        raise ValueError("unexpected content")
    if root[-1].get("points")!="20,60 70,28 120,52 170,60":
        raise ValueError("cue projection")
    if b"href" in d or b"script" in d or b"<!DOCTYPE" in d or b"image" in d:
        raise ValueError("external or non-geometric material")
    print("BF098 PASS: 14 fictional rights cards; no human material; abstract geometry")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo")
