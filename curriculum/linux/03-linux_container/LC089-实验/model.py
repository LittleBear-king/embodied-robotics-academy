"""Read-only fictional compatibility ticket, not a rollback tool."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def evaluate(name,state,candidate,proof):
    if type(candidate["approved"]) is not bool:
        raise ValueError("invalid approval")
    if not candidate["approved"]:
        return "deny:approval"
    if candidate["platform"] != state["platform"]:
        return "deny:platform"
    for stage,field in (("read","schema"),("write","schema"),("protocol","protocol"),("config","config")):
        if state[field] not in candidate[stage]:
            return "deny:"+stage
    if proof is None:
        return "unproven:missing"
    if (proof["candidate"],proof["generation"]) != (name,state["generation"]):
        return "unproven:identity"
    if type(proof["watermark"]) is not int or any(type(proof[k]) is not bool for k in ("read","write","business")):
        raise ValueError("invalid proof")
    if proof["watermark"] != state["watermark"]:
        return "deny:watermark"
    if not all(proof[k] for k in ("read","write","business")):
        return "unproven:behavior"
    return "paper_recovery"

if __name__=="__main__":
    d=load()
    for n,c in d["candidates"].items():
        print(n,evaluate(n,d["state"],c,d["checks"]))
    c=d["candidates"]["compatible"]
    print("old_evidence",evaluate("compatible",d["state"],c,dict(d["checks"],generation="g6")))
    print("old_watermark",evaluate("compatible",d["state"],c,dict(d["checks"],watermark=7)))
    print("real_rollback_and_recovery=NOT_RUN")
