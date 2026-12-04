"""Only checks evidence completeness of fabricated mechanical review packs."""
import json
from dataclasses import dataclass,replace

REQUIRED={"front_view","side_view","top_view","assumptions","blocking_issues","bare_skin_pair"}
@dataclass(frozen=True)
class Entry:
    kind:str
    revision:str
    status:str
    source:str
    frame:str="F0"

def review(entries,revision):
    chosen=[e for e in entries if e.revision==revision]
    seen={}
    for e in chosen:
        if (e.kind not in REQUIRED or e.kind in seen or not e.source
                or e.status not in {"present","unknown","blocking"}):
            return {"state":"invalid_record"}
        seen[e.kind]=e
    missing=REQUIRED-set(seen)
    if missing:
        return {"state":"incomplete","missing":sorted(missing)}
    if len({seen[k].frame for k in ("front_view","side_view","top_view")})!=1:
        return {"state":"frame_conflict"}
    flagged=[e.kind for e in chosen if e.status!="present"]
    if flagged:
        return {"state":"needs_followup","flags":sorted(flagged)}
    return {"state":"ready_for_offline_peer_review","evidence":len(seen)}

BASE=tuple(Entry(k,"fictional-r2","present",k+"-evidence") for k in sorted(REQUIRED))
if __name__=="__main__":
    print(json.dumps({"fictional_complete":review(BASE,"fictional-r2"),
         "unknown_pair":review([replace(e,status="unknown") if e.kind=="bare_skin_pair" else e
              for e in BASE],"fictional-r2")},sort_keys=True,indent=2))
