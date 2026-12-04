"""Static composition policy for fictional labels, not an OCI tool."""
import json
from copy import deepcopy
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def inspect(policy, image):
    if type(image["layers"]) is not list or any(type(x) is not list for x in image["layers"]):
        raise ValueError("bad layer shapes")
    parts = [x for layer in image["layers"] for x in layer]
    if any(type(x) is not str or not x for x in parts) or len(set(parts)) != len(parts):
        raise ValueError("bad part identity")
    seen = set(parts)
    reasons = []
    for k in ("platform","entry"):
        if image[k] != policy[k]:
            reasons.append("wrong:"+k)
    if image["settings"] != policy["settings"]:
        reasons.append("wrong:settings")
    reasons += ["missing:"+x for x in sorted(set(policy["required"])-seen)]
    reasons += ["forbidden:"+x for x in sorted(seen & set(policy["forbidden"]))]
    reasons += ["unreviewed:"+x for x in sorted(seen-set(policy["allow"])-set(policy["forbidden"]))]
    return tuple(reasons)

def rollback(policy, candidate, trusted_copy):
    first = inspect(policy,candidate)
    if not first:
        return "candidate_pass",first
    if inspect(policy,trusted_copy):
        return "recovery_unproven",first
    return "paper_recovery_verified",first

if __name__ == "__main__":
    d=load()
    for name, patch in d["scenarios"]:
        print(name,*rollback(d["policy"],dict(deepcopy(d["known"]),**patch),d["known"]))
    print("real_image_and_runtime=NOT_RUN")
