"""R094 toy archive candidate audit; never publishes or controls equipment."""
import hashlib
import json
from pathlib import Path

CHECKS={"nominal":"matched","known_negative":"correctly_refused","recovery_note":"present"}


def gate(d):
    if set(d)!={"scope","requested_use","artifact","sha256","tests","mandatory_open","optional_notices"} or d["scope"]!="synthetic_release_review":
        raise ValueError("wrong paper candidate")
    a=d["artifact"]
    if (not isinstance(a,str) or not a or
        set(d["tests"])-set(CHECKS) or
        any(not isinstance(x,str) or not x for k in ("mandatory_open","optional_notices") for x in d[k])):
        raise ValueError("incomplete or mistyped paper record")
    reasons=[]
    actual=hashlib.sha256(a.encode("utf-8")).hexdigest()
    if actual!=d["sha256"]:
        reasons.append("artifact_identity_mismatch")
    for name,expected in CHECKS.items():
        if name not in d["tests"]:
            reasons.append("required_evidence_missing:"+name)
        elif d["tests"][name]!=expected:
            reasons.append("required_evidence_failed:"+name)
    reasons.extend("unresolved_mandatory:"+name for name in d["mandatory_open"])
    if d["requested_use"]!="offline_archive":
        reasons.append("outside_allowed_paper_use")
    return {"status":"paper_archive_eligible" if not reasons else "paper_archive_refused",
            "reasons":sorted(reasons),"optional_notices":sorted(d["optional_notices"]),
            "real_publication":False,"performed_publication":False}


if __name__=="__main__":
    x=json.loads(Path(__file__).with_name("candidates.json").read_text())
    print(json.dumps({k:gate(v) for k,v in x.items()},ensure_ascii=False,sort_keys=True))
