"""Validate intentionally tiny fictional multimodal provenance."""
from collections import Counter
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
MODES=("vision","audio","pose")
def audit(rows):
    seen=set()
    result=[]
    counts={m:Counter() for m in MODES}
    for row in rows:
        if type(row) is not dict or set(row)!={"event","modalities"}: raise ValueError("event fields")
        event,modalities=row["event"],row["modalities"]
        if type(event) is not str or not event.strip() or event in seen: raise ValueError("event identity")
        seen.add(event)
        if type(modalities) is not dict or set(modalities)!=set(MODES): raise ValueError("declare every modality")
        out={}
        for mod in MODES:
            q=modalities[mod]
            if type(q) is not dict or set(q)!={"status","value","source","reason"}: raise ValueError("modality fields")
            s,v,source,reason=(q[k] for k in ("status","value","source","reason"))
            if s=="observed":
                if type(v) is not int or type(source) is not str or not source.strip() or reason is not None:
                    raise ValueError("observation needs integer, source and no reason")
                out[mod]=v
            elif s in ("missing","not_applicable"):
                if v is not None or source is not None or type(reason) is not str or not reason.strip():
                    raise ValueError("absent channel must not invent value or lineage")
                out[mod]=None
            else: raise ValueError("unknown status")
            counts[mod][s]+=1
        result.append(dict(event=event,values=out,vision_pose_ready=all(modalities[m]["status"]=="observed" for m in ("vision","pose"))))
    return dict(events=result,counts={k:dict(v) for k,v in counts.items()})
def load():
    return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__":print(json.dumps(audit(load()),indent=2))
