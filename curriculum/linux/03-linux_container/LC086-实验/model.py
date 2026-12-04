"""Synthetic document review only, not an SPDX/CycloneDX parser or scanner."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def audit(policy, doc):
    for k in ("subject","platform","scope"):
        if doc[k] != policy[k]:
            return "foreign:"+k
    versions = {}
    for ident,ver in doc["components"]:
        if type(ident) is not str or not ident or type(ver) is not str or ident in versions:
            return "deny:identity"
        versions[ident] = ver
    if any(not v for v in versions.values()):
        return "unproven:version"
    if set(versions) & set(policy["forbidden"]):
        return "deny:forbidden"
    graph = {name: set() for name in versions}
    for a,b in doc["edges"]:
        if a not in graph or b not in graph:
            return "deny:dangling_edge"
        graph[a].add(b)
    if doc["coverage"] != "complete":
        return "unproven:coverage"
    pool, reached = [policy["root"]], set()
    while pool:
        k=pool.pop()
        if k in graph and k not in reached:
            reached.add(k)
            pool.extend(graph[k]-reached)
    if not set(policy["required"]) <= reached:
        return "deny:required_closure"
    return "paper_pass"

def reassess(policy, original, corrected):
    previous = audit(policy,original)
    if previous == "paper_pass":
        return previous, "not_needed"
    return previous, "paper_recovery" if audit(policy,corrected)=="paper_pass" else "recovery_unproven"

if __name__=="__main__":
    d=load()
    p,b=d["policy"],d["baseline"]
    for name, patch in {
        "baseline":{}, "wrong_target":{"subject":"paper-other"},
        "partial":{"coverage":"unknown"}, "disconnected":{"edges":[["app","fmt"]]},
        "dangling":{"edges":[["app","absent"]]},
        "dev_only_build":{"components":b["components"]+[["dev","1"]]},
    }.items():
        print(name,*reassess(p,dict(b,**patch),b))
    print("real_artifact_and_runtime=NOT_RUN")
