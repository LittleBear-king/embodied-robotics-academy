"""Read-only classroom evidence on invented actions. Not a kernel policy."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def assess(policy, request, events):
    rid, action = request
    rule = policy["rules"].get(action, policy["default"])
    if rule not in ("allow","deny") or policy["mode"] not in ("enforce","observe"):
        raise ValueError("bad paper policy")
    observed = {}
    valid = {"policy":{"blocked","passed","would_block"},"business":{"completed"}}
    for key,identity,channel,result in events:
        if key != rid or identity != policy["identity"]:
            continue
        if channel not in valid or result not in valid[channel]:
            raise ValueError("bad evidence")
        if channel in observed:
            return "conflict"
        observed[channel] = result
    token = observed.get("policy")
    business = "business" in observed
    if token == "blocked" and business:
        return "conflict"
    if token is None:
        return "unproven:policy"
    if policy["mode"] == "observe":
        return "observe_only"
    if token == "would_block":
        return "unproven:enforcement"
    if rule == "deny":
        return "controlled_denial" if token=="blocked" else "unexpected_allow"
    if token == "blocked":
        return "unexpected_denial"
    return "complete" if business else "unproven:business"

def recovered(previous, candidate, requests, events):
    if previous["identity"] == candidate["identity"]:
        return False
    if candidate["mode"]!="enforce" or candidate["default"]!="deny" or candidate["rules"]!=previous["rules"]:
        return False
    required = [("p4","complete"),("p2","controlled_denial"),("p3","controlled_denial")]
    if not all(k in requests for k,_ in required):
        return False
    return all(assess(candidate,(k,requests[k]),events)==want for k,want in required)

if __name__=="__main__":
    d=load()
    for row in d["requests"]:
        print(row[0],assess(d["policy"],row,d["events"]))
    print("paper_recovery",recovered(d["policy"],dict(d["policy"],identity="paper-service-r3"),
                                    dict(d["requests"]),d["recovery"]))
    print("real_policy_and_recovery=NOT_RUN")
